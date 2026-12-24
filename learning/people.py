"""Turns motion capture of people into motions for the arm: the hand moves like their head.

The data is the Bandai Namco Research Motion Dataset (CC BY-NC 4.0): actors who walk, run, bow and wave in 15 moods."""
import re
import subprocess
from pathlib import Path

import numpy as np

SOURCE = "https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset"
FOLDER = "dataset/Bandai-Namco-Research-Motiondataset-1/data"
AXES = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.0]])  # theirs: left, up, forward. Ours: forward, left, up


def download(folder):
    if not (folder / FOLDER).exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", SOURCE, folder], check=True)
        subprocess.run(["git", "-C", folder, "checkout", "HEAD", "--", FOLDER], check=True)
    return sorted((folder / FOLDER).glob("*.bvh"))


def turn(axis, angle):
    s, c, o, i = np.sin(angle), np.cos(angle), np.zeros_like(angle), np.ones_like(angle)
    rows = {"X": [i, o, o, o, c, -s, o, s, c], "Y": [c, o, s, o, i, o, -s, o, c], "Z": [c, -s, o, s, c, o, o, o, i]}[axis]
    return np.stack(rows, -1).reshape(*angle.shape, 3, 3)


def read(path):
    """Position and rotation of every joint, in the arm's axes."""
    skeleton, motion = path.read_text().split("MOTION")
    names, parents, stack = [], [], []
    for word, *rest in filter(None, map(str.split, skeleton.splitlines())):
        if word in ("ROOT", "JOINT"):
            names.append(rest[0])
            parents.append(stack[-1] if stack else None)
        elif word == "{":
            stack.append(len(names) - 1)
        elif word == "}":
            stack.pop()
    numbers = np.array([line.split() for line in motion.strip().splitlines()[2:]], float).reshape(-1, len(names), 6)
    joints = {}
    for j, name in enumerate(names):
        z, x, y = np.radians(numbers[:, j, 3:]).T
        position, rotation = numbers[:, j, :3], turn("Z", z) @ turn("X", x) @ turn("Y", y)
        if parents[j] is not None:
            p, r = joints[names[parents[j]]]
            position, rotation = p + (r @ position[..., None])[..., 0], r @ rotation
        joints[name] = position, rotation
    return {name: (p @ AXES.T / 100, AXES @ r) for name, (p, r) in joints.items()}


def smooth(x, seconds, fps=30):
    """A moving average with soft edges."""
    n = int(seconds * fps) | 1
    window = np.hanning(n + 2)[1:-1]
    padded = np.concatenate([np.repeat(x[:1], n // 2, 0), x, np.repeat(x[-1:], n // 2, 0)])
    return np.apply_along_axis(np.convolve, 0, padded, window / window.sum(), "valid")


def vector(r):
    """Rotation matrices as an axis times an angle."""
    angle = np.arccos(np.clip((np.trace(r, axis1=1, axis2=2) - 1) / 2, -1, 1))
    axis = np.stack([r[:, 2, 1] - r[:, 1, 2], r[:, 0, 2] - r[:, 2, 0], r[:, 1, 0] - r[:, 0, 1]], 1)
    return axis * (0.5 / np.sinc(angle / np.pi))[:, None]


def head(joints, reference):
    """Where the head is and how it's turned while the body travels along, and how far the hands are out."""
    hips, facing = joints["Hips"][0], joints["Hips"][1] @ reference["Hips"].T
    heading = smooth(np.unwrap(np.arctan2(facing[:, 1, 0], facing[:, 0, 0]))[:, None], 1.5)[:, 0]
    back = turn("Z", -heading)
    ground = smooth(hips * [1, 1, 0], 1.2)
    place = (back @ (joints["Head"][0] - ground)[..., None])[..., 0]
    look = vector(back @ joints["Head"][1] @ reference["Head"].T)
    hands = sum(np.linalg.norm((joints[f"Hand_{s}"][0] - joints["Chest"][0])[:, :3], axis=1) for s in "LR") / 2
    return np.concatenate([place, look, hands[:, None]], 1)


def clips(folder):
    """(what, mood, motion) for every recording."""
    recordings = [(*path.stem.split("_")[1:3], read(path)) for path in download(Path(folder))]
    reference = {}
    for joint in ("Hips", "Head"):  # how the joints sit on somebody who walks normally
        mean = sum(joints[joint][1].mean(0) for what, mood, joints in recordings if (what, mood) == ("walk", "normal"))
        u, _, v = np.linalg.svd(mean)
        reference[joint] = u @ v
    return [(what, mood, head(joints, reference)) for what, mood, joints in recordings]
