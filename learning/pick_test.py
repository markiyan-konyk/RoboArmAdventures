"""Compares the learned grasp with a scripted one on arms that are more and more wrong: python pick_test.py"""
from pathlib import Path

import numpy as np
import torch

import ppo
from pick import CARRY, SPEED, STEPS, Pick


def solve(kinematics, place, yaw, q):
    """Joint angles that put the fingertips somewhere, pointing down (damped least squares)."""
    c, s, o = np.cos(yaw), np.sin(yaw), np.zeros_like(yaw)
    wanted = np.stack([o, -s, c, o, c, s, o - 1, o, o], 1).reshape(-1, 3, 3)
    error = lambda q: (lambda p, r: np.concatenate([place - p, 0.05 * np.cross(r, wanted, axis=1).sum(2)], 1))(*kinematics(q))
    for _ in range(60):
        e = error(q)
        j = np.stack([(e - error(q + 1e-4 * np.eye(6)[k])) / 1e-4 for k in range(6)], 2)
        back = j.transpose(0, 2, 1)
        q = q + np.clip((back @ np.linalg.solve(j @ back + 1e-5 * np.eye(6), e[..., None]))[..., 0], -0.2, 0.2)
    return q


def scripted(env):
    """Above the cube, down, close, up: the usual way."""
    x, y, yaw = env.sight.T
    side = np.arctan2(y, x)
    yaw = side + (yaw - side + np.pi / 4) % (np.pi / 2) - np.pi / 4  # the easiest of the four sides
    start = np.tile(np.radians([0, 60, -60, 0, -80, 0]), (env.count, 1))
    start[:, 0] = side
    at = lambda z, aside: np.stack([x + aside * np.sin(yaw), y - aside * np.cos(yaw), np.full_like(x, z)], 1)
    down = solve(env.kinematics, at(0.004, 0), yaw, start)
    beside = solve(env.kinematics, at(0.004, 0.003), yaw, down)
    above = solve(env.kinematics, at(0.04, 0.003), yaw, beside)
    home = np.tile(CARRY[:6], (env.count, 1))
    plan = [(14, above, 40), (26, beside, 40), (30, down, 40), (37, down, 5), (46, above, 5), (STEPS, home, 5)]  # until, where, grip
    begin, last = 0, env.command.copy()
    for end, joints, grip in plan:
        goal = np.column_stack([joints, np.full(env.count, np.radians(grip))])
        for step in range(begin, end):
            yield torch.from_numpy((last + (goal - last) * (step + 1 - begin) / (end - begin) - env.command) / SPEED)
        begin, last = end, goal


def lifted(chaos, policy=None, count=1000):
    env = Pick(count, seed=1, chaos=chaos)
    env.reset()
    env.restart(np.arange(count))
    script = scripted(env)
    for _ in range(STEPS - 1):
        with torch.no_grad():
            env.step(policy(env.observe()[0]) if policy else next(script))
    held = (env.batch.sense("hand_block")[:, 0] > 0) & (env.batch.sense("finger_block")[:, 0] > 0)
    return (held & (env.batch.qpos[:, 9] - env.size > 0.03)).mean()


def main():
    agent = ppo.Agent(Pick.seen, Pick.everything, Pick.actions)
    agent.load_state_dict(torch.load(Path(__file__).parents[1] / "policies/pick.pt"))
    print("how often the cube is lifted, of 1000 arms\n\n                       scripted   learned")
    for name, chaos in {"a perfect arm": 0, "a careful build": 0.5, "a normal build": 1, "a bad build": 1.5, "a terrible build": 2}.items():
        print(f"{name:22s} {lifted(chaos):8.0%} {lifted(chaos, agent.policy):9.0%}")


if __name__ == "__main__":
    main()
