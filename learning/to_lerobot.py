"""Makes a LeRobot dataset of simulated grasps: python to_lerobot.py --episodes 500

The policy from pick.py does the work. Every episode has another table, light, webcam and other cubes around, and says
which one to take. It can teach anything LeRobot trains: ACT, diffusion, or a pretrained model like SmolVLA."""
import argparse
import colorsys
from pathlib import Path

import numpy as np
import torch
from lerobot.datasets.lerobot_dataset import LeRobotDataset

from studio import HEIGHT, THINGS, WIDTH, Studio  # before the others, it chooses how to draw
from pick import STEPS, Pick
import ppo

ZOOM = 2
JOINTS = ["base", "shoulder", "elbow", "forearm", "wrist", "tool", "gripper"]
COLOURS = {"red": 0, "orange": 26, "yellow": 54, "green": 120, "blue": 216, "purple": 290}


def name(rgba):
    hue = 360 * colorsys.rgb_to_hsv(*rgba[:3])[0]
    return min(COLOURS, key=lambda c: abs((COLOURS[c] - hue + 180) % 360 - 180))


def tables(env, studio):
    """A new cube for every arm, others around it, and what to ask for."""
    block, *rivals = [studio.model.geom(g).id for g in ["block"] + [f"thing{THINGS + k}" for k in range(studio.rivals)]]
    env.reset()
    env.restart(np.arange(env.count))
    tasks = []
    for i, cube in enumerate(env.look()):
        colour = None
        while colour is None or colour in (name(studio.looks[i]["geom_rgba"][g]) for g in rivals):  # never two of the same
            studio.restyle(i, cube[:2])
            colour = name(studio.looks[i]["geom_rgba"][block])
        tasks.append(f"pick up the {colour} cube")
    return tasks


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--episodes", type=int, default=500)
    options.add_argument("--arms", type=int, default=16)
    options.add_argument("--alone", action="store_true", help="one cube at a time, for policies that don't read")
    options.add_argument("--save", default="cubes")
    options = options.parse_args()

    joints = {"dtype": "float32", "shape": (7,), "names": JOINTS}
    dataset = LeRobotDataset.create("roboarm/cubes", fps=17, root=options.save, robot_type="roboarm", features={
        "observation.images.above": {"dtype": "video", "shape": (ZOOM * HEIGHT, ZOOM * WIDTH, 3), "names": ["height", "width", "channels"]},
        "observation.state": joints, "action": joints})

    agent = ppo.Agent(Pick.seen, Pick.everything, Pick.actions)
    agent.load_state_dict(torch.load(Path(__file__).parents[1] / "policies/pick.pt"))
    env, studio = Pick(options.arms), Studio(options.arms, zoom=ZOOM, rivals=0 if options.alone else 2)
    saved, tried = 0, 0
    while saved < options.episodes:
        tasks, episodes = tables(env, studio), [[] for _ in range(options.arms)]
        for step in range(STEPS - 1):
            state = env.command.copy()
            pictures = [studio.picture(i, q).transpose(1, 2, 0) for i, q in enumerate(env.batch.qpos)]
            env.sight[:] = env.look()
            with torch.no_grad():
                env.step(agent.policy(env.observe()[0]))
            for i, episode in enumerate(episodes):
                episode.append({"observation.images.above": pictures[i], "observation.state": state[i].astype(np.float32),
                                "action": env.command[i].astype(np.float32), "task": tasks[i]})
        lifted = env.batch.qpos[:, 9] > 0.03
        tried += options.arms
        for episode in (e for e, good in zip(episodes, lifted) if good):
            if saved < options.episodes:
                for frame in episode:
                    dataset.add_frame(frame)
                dataset.save_episode()
                saved += 1
        print(f"{saved} episodes, {tried} tried", flush=True)
    dataset.finalize()


if __name__ == "__main__":
    main()
