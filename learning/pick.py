"""Learns to pick up a cube without feeling its own joints: python pick.py --minutes 60

Every simulated arm is a little wrong in its own way (crooked horns, weak servos, slippery cubes, a slow
camera), so the policy has to work on all of them. The real arm is one more."""
import argparse
import math
import os
from pathlib import Path

import mujoco
import numpy as np
import torch

import network
import ppo
from sim import HOME, Batch, Kinematics, load

READY = np.concatenate([HOME[:6], np.radians([40])])
CARRY = np.radians([0, 78.0, -85.0, 0, -83.0, 0, 5])  # where it ends up with the cube
STEPS, TICKS = 64, 3                    # decisions per attempt, ticks per decision
SPEED = np.array([0.08] * 6 + [0.12])   # radians per decision


class Pick:
    seen, everything, actions = 32, 60, 7

    def __init__(self, count, seed=0, chaos=1.0, ramp=0.35):
        """The faults grow to `chaos` over the first part of the training, `ramp`."""
        self.count, self.rng, self.chaos, self.ramp, self.progress = count, np.random.default_rng(seed), chaos, ramp, 1.0
        self.model = load("pick.xml")
        self.scratch = mujoco.MjData(self.model)
        self.kinematics = Kinematics(self.model)
        self.batch = Batch(self.model, count, os.cpu_count())
        self.lowest, self.highest = self.model.jnt_range[:7].T
        self.block, self.table = self.model.geom("block").id, self.model.geom("table").id
        self.goal = self.kinematics(CARRY[None])[0][0]
        n = count
        self.command = np.zeros((n, 7))
        self.previous = np.zeros((n, 7))
        self.pending = np.zeros((n, 4, 7))     # commands still on their way to the servos
        self.offset = np.zeros((n, 7))
        self.lag = np.zeros(n, int)
        self.size = np.zeros(n)
        self.traits = np.zeros((n, 4))
        self.camera_bias = np.zeros((n, 3))    # x, y, yaw
        self.camera_blind = np.zeros(n)        # stops seeing the cube when the hand is this close
        self.camera_lag = np.zeros(n, int)
        self.past = np.zeros((n, 4, 3))
        self.sight = np.zeros((n, 3))
        self.time = np.zeros(n, int)
        self.success = np.zeros(n, bool)
        self.finished = []

    def uniform(self, low, high, *shape):
        return self.rng.uniform(low, high, shape)

    def reset(self):
        self.restart(np.arange(self.count))
        self.time[:] = self.rng.integers(0, STEPS, self.count)
        return self.observe()

    def restart(self, who):
        """A new cube, and a new arm that is wrong in new ways."""
        n, chaos = len(who), self.chaos * (1 if self.progress >= self.ramp else 0.3 + 0.7 * self.progress / self.ramp)
        around = lambda spread, *shape: np.exp(self.uniform(-1, 1, *shape) * math.log(1 + spread * chaos))
        self.offset[who] = np.clip(self.rng.normal(0, 1.2, (n, 7)), -2.5, 2.5) * np.radians(1) * chaos
        self.lag[who] = self.rng.integers(0, 3, n)
        self.size[who] = self.uniform(0.0065, 0.009, n)
        self.traits[who] = np.stack([around(0.5, n), around(0.25, n), around(0.6, n), around(1.0, n)], 1)
        table = self.uniform(-0.0015, 0.0015, n) * chaos
        for k, i in enumerate(who):
            m, base = self.batch.models[i], self.model
            stiffness, strength, friction, drag = self.traits[i]
            m.actuator_gainprm[:, 0] = base.actuator_gainprm[:, 0] * stiffness
            m.actuator_biasprm[:, 1] = base.actuator_biasprm[:, 1] * stiffness
            m.actuator_biasprm[:, 2] = base.actuator_biasprm[:, 2] * stiffness**0.5
            m.actuator_forcerange[:] = base.actuator_forcerange * strength
            m.dof_frictionloss[:7] = base.dof_frictionloss[:7] * drag
            m.geom_friction[:, 0] = base.geom_friction[:, 0] * friction
            m.geom_size[self.block] = self.size[i]
            m.body_mass[-1] = 1000 * (2 * self.size[i]) ** 3
            m.body_inertia[-1] = m.body_mass[-1] * (2 * self.size[i]) ** 2 / 6
            m.geom_pos[self.table, 2] = table[k]
            mujoco.mj_setConst(m, self.scratch)

        x, y = self.spots(n)
        yaw = self.uniform(-math.pi, math.pi, n)
        self.batch.state[who] = 0
        self.batch.qpos[who, :7] = READY + self.offset[who]
        self.batch.qpos[who, 7:14] = np.stack([x, y, self.size[who] + table,
                                               np.cos(yaw / 2), 0 * yaw, 0 * yaw, np.sin(yaw / 2)], 1)
        self.batch.sensors[who] = 0
        self.command[who] = READY
        self.previous[who] = 0
        self.pending[who] = READY
        self.camera_bias[who] = self.rng.normal(0, [0.002, 0.002, 0.07], (n, 3)) * chaos
        self.camera_blind[who] = np.where(self.uniform(0, 1, n) < 0.5, 1.0, self.uniform(0.02, 0.06, n))
        self.camera_lag[who] = self.rng.integers(1, 4, n)
        self.sight[who] = self.look()[who] + self.camera_bias[who]
        self.past[who] = self.sight[who][:, None]
        self.time[who] = 0
        self.success[who] = False

    def spots(self, n):
        """Places on the table in reach of the hand and clear of the feet."""
        reach, side = self.uniform(0.095, 0.133, n), self.uniform(-1.0, 1.0, n)
        x, y = reach * np.cos(side), reach * np.sin(side)
        blocked = np.hypot(x - 0.084, np.abs(y) - 0.037) < 0.025
        if blocked.any():
            x[blocked], y[blocked] = self.spots(blocked.sum())
        return x, y

    def look(self):
        w, x, y, z = self.batch.qpos[:, 10:14].T
        yaw = np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
        return np.concatenate([self.batch.qpos[:, 7:9], yaw[:, None]], 1)

    def observe(self):
        tip, rotation = self.kinematics(self.command)
        seen = features(self.command, tip, rotation, self.sight, self.previous, self.time / STEPS)
        true_tip, block = self.batch.sense("tip"), self.batch.qpos[:, 7:10]
        flags = np.concatenate([self.batch.sense(s) for s in ("hand_block", "finger_block", "hand_table", "finger_table")], 1) > 0
        everything = np.concatenate([seen, 20 * (block - true_tip), 20 * (block - self.goal), 10 * self.offset, flags,
                                     100 * self.size[:, None], self.traits, 0.5 * self.lag[:, None],
                                     5 * (self.batch.qpos[:, :5] - self.command[:, :5])], 1)
        return torch.from_numpy(seen).float(), torch.from_numpy(everything).float()

    def drive(self, command):
        """The same as step, for a policy that says where the joints should be."""
        return self.step(torch.from_numpy((command - self.command) / SPEED))

    def step(self, action):
        action = np.clip(action.numpy(), -1, 1).astype(float)
        self.command[:] = np.clip(self.command + SPEED * action, self.lowest, self.highest)
        ramp = np.arange(1, TICKS + 1)[None, :, None] / TICKS
        ticks = self.pending[:, -1:] + (self.command[:, None] - self.pending[:, -1:]) * ramp
        queue = np.concatenate([self.pending, ticks], 1)
        now = np.arange(TICKS)[None] + 4 - self.lag[:, None]
        self.batch.step(np.take_along_axis(queue, now[..., None], 1) + self.offset[:, None])
        self.pending[:] = queue[:, -4:]

        tip, block = self.batch.sense("tip"), self.batch.qpos[:, 7:10]
        distance = np.linalg.norm(tip - block, axis=1)
        self.past = np.concatenate([self.past[:, 1:], self.look()[:, None]], 1)
        late = np.take_along_axis(self.past, 3 - self.camera_lag[:, None, None], 1)[:, 0]
        late = late + self.camera_bias + self.rng.normal(0, [0.0005, 0.0005, 0.02], (self.count, 3))
        visible = distance > self.camera_blind
        self.sight[visible] = late[visible]

        held = (self.batch.sense("hand_block")[:, 0] > 0) & (self.batch.sense("finger_block")[:, 0] > 0)
        height = np.clip((block[:, 2] - self.size) / 0.04, 0, 1) * held
        away = np.abs(self.command[:, :6] - CARRY[:6])
        home = 1 - np.minimum(away, 1).mean(1) + np.exp(-((away / 0.15) ** 2).mean(1))
        self.success = held & (np.linalg.norm(block - self.goal, axis=1) < 0.02)
        pushing = (self.batch.sense("hand_table") + self.batch.sense("finger_table"))[:, 0] > 0
        reward = (1 - np.tanh(12 * distance) + 0.5 * np.exp(-((distance / 0.012) ** 2))  # get close
                  + held + 2 * height                                                    # grasp and lift
                  + 3 * (height == 1) * home + self.success                              # bring it to the middle
                  - 0.05 * (action**2).sum(1) - 0.05 * ((action - self.previous) ** 2).sum(1) - 0.2 * pushing)  # gently
        self.previous[:] = action

        self.time += 1
        done = self.time >= STEPS
        if done.any():
            who = np.flatnonzero(done)
            lifted = held & (block[:, 2] - self.size > 0.03)
            self.finished += np.stack([lifted, self.success], 1)[who].tolist()
            self.restart(who)
        return *self.observe(), torch.from_numpy(0.2 * reward).float(), torch.from_numpy(done)


def features(command, tip, rotation, sight, previous, time):
    """What the policy sees. src/picker.cpp builds the same list."""
    block = np.concatenate([sight[:, :2], np.full((len(sight), 1), 0.0075)], 1)
    towards = block - tip
    local = (rotation.transpose(0, 2, 1) @ towards[:, :, None])[:, :, 0]
    twist = 4 * (np.arctan2(rotation[:, 1, 1], rotation[:, 0, 1]) - sight[:, 2])
    return np.concatenate([command - HOME, 10 * tip, rotation[:, :, 0], rotation[:, :, 1], 10 * towards, 10 * local,
                           np.cos(twist)[:, None], np.sin(twist)[:, None], previous, time[:, None]], 1)


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--minutes", type=float, default=60)
    options.add_argument("--arms", type=int, default=512)
    options.add_argument("--start", help="go on from this file")
    options.add_argument("--save", default=str(Path(__file__).parents[1] / "policies/pick.pt"))
    options = options.parse_args()

    torch.manual_seed(0)
    env = Pick(options.arms, ramp=0 if options.start else 0.35)
    agent = ppo.Agent(env.seen, env.everything, env.actions)
    if options.start:
        agent.load_state_dict(torch.load(options.start))
    history = []

    def save():
        torch.save(agent.state_dict(), options.save)
        network.save(agent.policy, Path(options.save).with_suffix(".net"))  # for src/picker.cpp

    def report(step, seconds, agent, reward):
        history.append(reward)
        if len(history) % 25 == 0:
            lifted, home = np.mean(env.finished[-4096:] or [[0, 0]], 0)
            print(f"{seconds / 60:5.1f} min  {step / 1e6:5.1f}M steps  reward {np.mean(history[-25:]):.3f}  "
                  f"lifted {lifted:.1%}  brought home {home:.1%}", flush=True)
            save()

    if options.start:  # careful with what it already knows
        ppo.train(env, agent, options.minutes, report, rate=2e-4, curiosity=0)
    else:
        ppo.train(env, agent, options.minutes, report)
    save()


if __name__ == "__main__":
    main()
