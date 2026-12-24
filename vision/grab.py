"""Picks up a cube straight from the webcam picture. Start build/follow first, then python vision/grab.py

The webcam has to know the table: python vision/cubes.py --learn. The policy comes from learning/pixels.py.
With --lerobot it runs one that was trained with LeRobot instead."""
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch

import link
from cubes import FILE, Camera

sys.path.append(str(Path(__file__).parents[1] / "learning"))
from pixels import FAR, HEIGHT, LEFT, POLICIES, SPAN, WIDTH, Eyes, body
from pick import READY, SPEED, STEPS

parser = link.options(__doc__)
parser.add_argument("--lerobot", help="folder of a trained policy: .../checkpoints/last/pretrained_model")
parser.add_argument("--task", default="pick up the red cube", help="what to tell it")
options = parser.parse_args()

camera = Camera(**np.load(FILE))
scale = WIDTH / SPAN
above = np.array([[0, -scale, scale * LEFT], [-scale, 0, scale * FAR], [0, 0, 1]]) @ camera.back


def straighten(frame, zoom=1):
    """The table as if seen from above."""
    big = cv2.warpPerspective(frame, np.diag([4, 4, 1]) @ above, (4 * WIDTH, 4 * HEIGHT))
    return cv2.cvtColor(cv2.resize(big, (zoom * WIDTH, zoom * HEIGHT), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)


class Ours:
    def __init__(self):
        self.policy = Eyes().eval()
        self.policy.load_state_dict(torch.load(POLICIES / "pixels.pt"))

    def restart(self, frame):
        self.before, self.action, self.step = self.see(frame), np.zeros(7), 0

    def see(self, frame):
        return torch.from_numpy(straighten(frame).transpose(2, 0, 1))[None]

    def __call__(self, frame, command):
        seen = torch.from_numpy(body(command[None], self.action[None], np.array([self.step / STEPS]))).float()
        with torch.no_grad():
            self.action = self.policy(self.before, self.see(frame), seen)[0][0].numpy().clip(-1, 1)
        self.step += 1
        return command + SPEED * self.action


class Theirs:
    def __init__(self):
        from lerobot_test import ZOOM, Trained
        self.policy, self.zoom = Trained(options.lerobot), ZOOM

    def restart(self, frame):
        self.policy.restart()

    def __call__(self, frame, command):
        return self.policy(straighten(frame, self.zoom)[None], command[None], [options.task])[0]


def settle(joints, seconds):
    link.tell("joints", *map(float, joints))
    end = time.time() + seconds
    while time.time() < end:
        frame = next(pictures)
    return frame


policy = Theirs() if options.lerobot else Ours()
pictures = link.frames(options.camera, options.blind)
while True:
    policy.restart(settle(READY, 3))
    command = READY.copy()
    for _ in range(STEPS):
        tick = time.time()
        command = policy(next(pictures), command)
        link.tell("joints", *map(float, command))
        time.sleep(max(0, tick + 0.06 - time.time()))
    settle(command, 2)
    if options.blind:
        break
