"""Measures how crooked the horns are, with nothing but the webcam: python vision/measure.py, then build/poses

The arm holds a cube and goes through thirty poses. The webcam sees where the cube really is each time. There's only
one set of joint errors, and only one place for the webcam, that explains all thirty pictures. The base and the tool
can't be measured this way: turning them looks the same as moving the webcam or the cube."""
import socket
import sys
from pathlib import Path

import cv2
import numpy as np

import link
from cubes import COLOURS

sys.path.append(str(Path(__file__).parents[1] / "learning"))
from sim import Kinematics, load

JOINTS = ["shoulder", "elbow", "forearm", "wrist"]


def find(frame, colour):
    """The middle of the biggest spot of this colour."""
    hue, colourful, bright = cv2.split(cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2HSV))
    near = np.abs((hue.astype(int) - COLOURS[colour] + 90) % 180 - 90) < 12
    _, _, stats, middles = cv2.connectedComponentsWithStats((near & (colourful > 90) & (bright > 50)).astype(np.uint8))
    best = 1 + stats[1:, cv2.CC_STAT_AREA].argmax() if len(stats) > 1 else 0
    return middles[best] if best and stats[best, cv2.CC_STAT_AREA] > 80 else None


class Guess:
    """Everything that isn't known: the webcam (7 numbers), the joint errors (4) and how the cube is held (3)."""

    kinematics = Kinematics(load("pick.xml"))
    # What to expect of the last eight before looking, and how sure that is.
    usual = np.array([0, *[0] * 4, -0.004, 0.0015, 0])                  # focal length, joints, cube in the hand
    spread = np.array([0.2, *[0.06] * 4, 0.004, 0.003, 0.004])

    def __init__(self, poses, seen, size):
        self.poses, self.seen, self.size = poses, seen, size

    def predict(self, x):
        turn, move, focal, crooked, held = x[:3], x[3:6], np.exp(x[6]) * 1.2 * self.size[0], x[7:11], x[11:]
        q = self.poses.copy()
        q[:, 1:5] += crooked
        tip, rotation = self.kinematics(q)
        points = tip + (rotation @ held[:, None])[..., 0]
        matrix = np.array([[focal, 0, self.size[0] / 2], [0, focal, self.size[1] / 2], [0, 0, 1]])
        camera = points @ cv2.Rodrigues(turn)[0].T + move
        pixels = camera @ matrix.T
        return pixels[:, :2] / np.maximum(pixels[:, 2:], 0.05)

    def wrong(self, x):
        off = np.linalg.norm(self.predict(x) - self.seen, axis=1)
        trust = np.sqrt(np.minimum(1, 6 / (off + 1e-9)))  # a picture that went wrong shouldn't spoil the others
        errors = ((self.predict(x) - self.seen) * trust[:, None]).ravel()
        return np.concatenate([errors, (x[6:] - self.usual) / self.spread])

    def solve(self, x):
        """Levenberg-Marquardt."""
        damping, wrong = 1e-2, self.wrong(x)
        for _ in range(60):
            slope = np.stack([(self.wrong(x + 1e-6 * e) - wrong) / 1e-6 for e in np.eye(len(x))], 1)
            normal = slope.T @ slope
            step = np.linalg.solve(normal + damping * np.diag(np.diag(normal) + 1e-9), -slope.T @ wrong)
            better = self.wrong(x + step)
            if better @ better < wrong @ wrong:
                x, wrong, damping = x + step, better, damping / 5
            else:
                damping *= 4
        return x, wrong @ wrong


def starts():
    """Webcams in front of the arm, looking at it."""
    for side in np.radians([-45, -15, 15, 45]):
        for up in np.radians([15, 45]):
            eye = np.array([0.08, 0, 0.08]) + 0.5 * np.array([np.cos(up) * np.cos(side), np.cos(up) * np.sin(side), np.sin(up)])
            ahead = np.array([0.08, 0, 0.08]) - eye
            ahead /= np.linalg.norm(ahead)
            right = np.cross(ahead, [0, 0, 1])
            right /= np.linalg.norm(right)
            view = np.stack([right, np.cross(ahead, right), ahead])
            yield np.concatenate([cv2.Rodrigues(view)[0][:, 0], -view @ eye, Guess.usual])


def main():
    parser = link.options(__doc__)
    parser.add_argument("--colour", default="green", choices=COLOURS, help="of the cube. Nothing else in the picture should have it")
    options = parser.parse_args()
    ears = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ears.bind(("127.0.0.1", 5006))
    ears.setblocking(False)
    poses, seen = [], []
    print("Now start build/poses.")
    for frame in link.frames(options.camera, options.blind):
        cube = find(frame, options.colour)
        try:
            what, *numbers = ears.recv(400).decode().split()
        except BlockingIOError:
            what = ""
        if what == "pose" and cube is not None:
            poses.append([float(n) for n in numbers] + [0])
            seen.append(cube)
        if what == "done":
            break
        if cube is not None:
            cv2.circle(frame, cube.astype(int), 12, (255, 255, 255), 2, cv2.LINE_AA)
    if len(poses) < 15:
        raise SystemExit(f"The cube was only visible in {len(poses)} poses. Move the webcam, or use another colour.")

    guess = Guess(np.array(poses), np.array(seen), frame.shape[1::-1])
    x, _ = min((guess.solve(x) for x in starts()), key=lambda result: result[1])
    off = np.linalg.norm(guess.predict(x) - guess.seen, axis=1)
    print(f"\n{len(poses)} pictures explained to within {np.median(off):.1f} pixels")
    for name, angle in zip(JOINTS, np.degrees(x[7:11])):
        print(f"  {name:9s}{angle:+5.1f}° off")
    link.tell("crooked", *map(float, x[7:11]))


if __name__ == "__main__":
    main()
