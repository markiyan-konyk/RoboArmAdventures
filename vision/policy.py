"""Runs a policy that was trained with LeRobot. Start build/follow first, then
python vision/policy.py learning/outputs/act/checkpoints/last/pretrained_model

The webcam has to know the table: python vision/cubes.py --learn."""
import sys
import time
from pathlib import Path

import numpy as np

import link
from cubes import FILE, Camera

sys.path.append(str(Path(__file__).resolve().parents[1] / "learning"))
from lerobot_test import ZOOM, Trained
from pick import READY, STEPS

parser = link.options(__doc__)
parser.add_argument("folder")
parser.add_argument("--task", default="pick up the red cube", help="what to tell it")
options = parser.parse_args()
camera, policy = Camera(**np.load(FILE)), Trained(options.folder)
pictures = link.frames(options.camera, options.blind)


def settle(joints, seconds):
    link.tell("joints", *map(float, joints))
    end = time.time() + seconds
    while time.time() < end:
        next(pictures)


while True:
    settle(READY, 3)
    policy.restart()
    command = READY.copy()
    for _ in range(STEPS):
        tick = time.time()
        picture = camera.straighten(next(pictures), ZOOM)
        command = policy(picture[None], command[None], [options.task])[0]
        link.tell("joints", *map(float, command))
        time.sleep(max(0, tick + 0.06 - time.time()))
    settle(command, 2)
