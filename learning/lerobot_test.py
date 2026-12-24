"""Tries a policy trained with LeRobot in the simulation: python lerobot_test.py outputs/act/checkpoints/last/pretrained_model"""
import argparse

import numpy as np
import torch
from lerobot.configs.policies import PreTrainedConfig
from lerobot.policies.factory import get_policy_class, make_pre_post_processors

from studio import Studio
from pick import STEPS, Pick
from to_lerobot import ZOOM, tables


class Trained:
    """Any LeRobot policy. Gets pictures (height x width x 3) and the last commands, returns the next ones."""

    def __init__(self, folder):
        config = PreTrainedConfig.from_pretrained(folder)
        config.device = self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.policy = get_policy_class(config.type).from_pretrained(folder, config=config)
        here = {"device_processor": {"device": self.device}}
        self.before, self.after = make_pre_post_processors(config, pretrained_path=folder, preprocessor_overrides=here)

    def restart(self):
        self.policy.reset()

    @torch.no_grad()
    def __call__(self, pictures, commands, tasks):
        seen = {"observation.images.above": torch.from_numpy(pictures.transpose(0, 3, 1, 2)).float() / 255,
                "observation.state": torch.from_numpy(commands).float(), "task": tasks}
        return self.after(self.policy.select_action(self.before(seen))).cpu().numpy()


def main():
    options = argparse.ArgumentParser()
    options.add_argument("folder")
    options.add_argument("--arms", type=int, default=16)
    options.add_argument("--rounds", type=int, default=4)
    options.add_argument("--alone", action="store_true", help="one cube at a time")
    options = options.parse_args()

    policy, lifted = Trained(options.folder), []
    env, studio = Pick(options.arms, seed=1), Studio(options.arms, seed=1, zoom=ZOOM, rivals=0 if options.alone else 2)
    for _ in range(options.rounds):
        tasks = tables(env, studio)
        policy.restart()
        for _ in range(STEPS - 1):
            pictures = np.stack([studio.picture(i, q).transpose(1, 2, 0) for i, q in enumerate(env.batch.qpos)])
            env.drive(policy(pictures, env.command, tasks))
        lifted += (env.batch.qpos[:, 9] > 0.03).tolist()
        print(f"lifted {np.mean(lifted):.0%} of {len(lifted)}", flush=True)


if __name__ == "__main__":
    main()
