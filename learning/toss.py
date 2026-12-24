"""Learns to throw a cube into a mug: python toss.py

A throw is ten numbers: where the shoulder, elbow and wrist start and end, how long the swing takes, how far apart the
three set off and when the fingers open. The cross-entropy method finds them: try many, keep the best, try more like
those. Every throw is tried on many arms that are a little wrong, so what wins is what works on all of them."""
import argparse
import math
import os
from pathlib import Path

import mujoco
import numpy as np

from sim import Batch, Kinematics, load

DISTANCES = (0.24, 0.28, 0.32, 0.36)  # from the middle of the base to the middle of the mug
RIM, ROUND = 0.06, 0.026              # height of the mug, and how far off the middle still goes in
WORLDS, FASTEST = 16, math.radians(6)
CLOSED, OPEN = math.radians(6), math.radians(48)
#                shoulder elbow wrist   shoulder elbow wrist   swing  elbow  wrist  open
LOWEST = np.array([80, -105, -60,         30, -80, -60,          0.10,  0.0,  0.0,  0.04])
HIGHEST = np.array([170, -20, 60,         110, 0, 60,            0.45,  0.12, 0.2,  0.55])


class Throws:
    def __init__(self, tries):
        self.tries, self.rng = tries, np.random.default_rng(0)
        self.model, n = load("pick.xml"), tries * WORLDS
        self.batch, self.kinematics = Batch(self.model, n, os.cpu_count()), Kinematics(self.model)
        self.offset = np.zeros((n, 7))
        self.lag, self.held = np.zeros(n, int), np.zeros(n)

    def new_worlds(self, shared=True):
        """Arms that are a little wrong. Every try gets the same ones, so that the comparison is fair."""
        n = len(self.lag)
        for w in range(WORLDS if shared else n):
            offset = np.clip(self.rng.normal(0, 1.2, 7), -2.5, 2.5) * math.radians(1)
            stiff, strong, slippery = np.exp(self.rng.uniform(-1, 1, 3) * np.log([1.3, 1.2, 1.4]))
            lag, held = self.rng.integers(0, 3), self.rng.uniform(-0.008, -0.004)
            for i in range(w, n, WORLDS) if shared else [w]:
                m, base = self.batch.models[i], self.model
                m.actuator_gainprm[:, 0] = base.actuator_gainprm[:, 0] * stiff
                m.actuator_biasprm[:, 1] = base.actuator_biasprm[:, 1] * stiff
                m.actuator_forcerange[:] = base.actuator_forcerange * strong
                m.geom_friction[:, 0] = base.geom_friction[:, 0] * slippery
                self.offset[i], self.lag[i], self.held[i] = offset, lag, held

    def land(self, throws):
        """Where the cube is, forward and left, when it comes down to the height of the mug."""
        x = np.repeat(throws, WORLDS, 0)
        start, end = np.radians(x[:, :3]), np.radians(x[:, 3:6])
        n, grip = len(x), np.full(len(x), math.radians(16))
        q = np.zeros((n, 7))
        q[:, [1, 2, 4]], q[:, 6] = start, grip
        q += self.offset
        tip, rotation = self.kinematics(q)
        middle = tip + rotation[:, :, 0] * self.held[:, None] + 0.0015 * rotation[:, :, 1]
        self.batch.state[:] = 0
        self.batch.qpos[:, :7], self.batch.qpos[:, 7:10] = q, middle
        for i in range(n):
            mujoco.mju_mat2Quat(self.batch.qpos[i, 10:14], rotation[i].ravel())

        now = q - self.offset
        queue, landed = [now.copy()] * 4, np.full((n, 2), 9.0)
        for tick in range(65):
            time = (tick - 10) * 0.02  # it holds still for a moment first
            goal = now.copy()
            for k, j in enumerate((1, 2, 4)):
                late = 0 if k == 0 else x[:, 6 + k]
                part = np.clip((time - late) / x[:, 6], 0, 1)
                goal[:, j] = start[:, k] + (end - start)[:, k] * part
            goal[:, 6] = np.where(time > x[:, 9], OPEN, CLOSED)
            now = now + np.clip(goal - now, -FASTEST, FASTEST)
            queue.append(now.copy())
            command = np.stack(queue[-3:])[2 - self.lag, np.arange(n)]
            before = self.batch.qpos[:, 7:10].copy()
            self.batch.step((command + self.offset)[:, None])
            after = self.batch.qpos[:, 7:10]
            down = (before[:, 2] > RIM) & (after[:, 2] <= RIM) & (landed[:, 0] == 9)
            part = ((before[:, 2] - RIM) / (before[:, 2] - after[:, 2] + 1e-9))[:, None]
            landed[down] = (before + part * (after - before))[down, :2]
        return landed.reshape(-1, WORLDS, 2)


def learn(throws, distance, mean, spread, rounds):
    best, score = mean, 9.0
    for k in range(rounds):
        throws.new_worlds()
        tries = np.clip(mean + spread * throws.rng.normal(size=(throws.tries, len(mean))), LOWEST, HIGHEST)
        tries[0], tries[1] = mean, best
        off = np.linalg.norm(throws.land(tries) - [distance, 0], axis=2)
        cost = np.minimum(off, 0.3).mean(1) - 0.05 * (off < ROUND).mean(1)
        elite = tries[np.argsort(cost)[: throws.tries // 8]]
        mean, spread = 0.2 * mean + 0.8 * elite.mean(0), 0.2 * spread + 0.8 * elite.std(0) + 0.002 * (HIGHEST - LOWEST)
        if cost.min() < score:
            best, score = tries[cost.argmin()], cost.min()
    throws.new_worlds(shared=False)
    off = np.linalg.norm(throws.land(np.tile(mean, (throws.tries, 1))) - [distance, 0], axis=2)
    print(f"{1000 * distance:.0f} mm: {np.median(off) * 1000:4.0f} mm off, {(off < ROUND).mean():4.0%} in the mug", flush=True)
    return mean, spread


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--rounds", type=int, default=60)
    options.add_argument("--save", default=str(Path(__file__).parents[1] / "policies/toss.txt"))
    options = options.parse_args()
    throws, mean, spread, lines = Throws(64), (LOWEST + HIGHEST) / 2, (HIGHEST - LOWEST) / 3, []
    for distance in DISTANCES:
        mean, spread = learn(throws, distance, mean, spread, options.rounds)
        lines.append(" ".join([f"{distance:g}"] + [f"{v:.4g}" for v in mean]))
        spread = (HIGHEST - LOWEST) / 12
    Path(options.save).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
