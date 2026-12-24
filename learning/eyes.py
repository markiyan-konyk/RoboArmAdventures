"""Learns to find a cube of any colour, on any table, from pictures that never existed: python eyes.py --minutes 25

A small network says where the cube is, how it's turned, and how sure it is. It only ever sees simulated pictures
(domain randomisation, Tobin et al., 2017). vision/cubes.py --network uses it on real ones."""
import argparse
import math
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from studio import FAR, HEIGHT, LEFT, LEVEL, SPAN, WIDTH, Studio

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
ASIDE, READY = np.radians([88, 120, -100, 0, -40, 0, 40]), np.radians([0, 98, -88, 0, -35, 0, 40])


class Eyes(nn.Module):
    """A map of where the cube could be. Its centre of mass is the answer, and what's there says how it's turned."""

    def __init__(self, width=24):
        super().__init__()
        layers = [nn.Conv2d(3, width, 5, 2, 2)]
        for reach in (1, 2, 4, 8):
            layers += [nn.BatchNorm2d(width), nn.ELU(), nn.Conv2d(width, width, 3, 1, reach, reach)]
        self.look = nn.Sequential(*layers, nn.BatchNorm2d(width), nn.ELU())
        self.map = nn.Conv2d(width, 1, 1)
        self.tell = nn.Sequential(nn.Linear(width, 32), nn.ELU(), nn.Linear(32, 5))

    def forward(self, pictures):
        x = self.look(pictures.float() / 127.5 - 1)
        n, _, h, w = x.shape
        map = self.map(x).flatten(1).softmax(1).view(n, h, w)
        across = (map.sum(1) * torch.linspace(0.5 / w, 1 - 0.5 / w, w)).sum(1)
        down = (map.sum(2) * torch.linspace(0.5 / h, 1 - 0.5 / h, h)).sum(1)
        ahead, left = FAR - down * SPAN * HEIGHT / WIDTH, LEFT - across * SPAN
        nudge, turn, doubt = self.tell((x * map[:, None]).sum((2, 3))).split([2, 2, 1], 1)
        return torch.stack([ahead, left], 1) + 0.002 * nudge, turn, 0.001 + 0.03 * torch.sigmoid(doubt[:, 0])


def scenes(count, seed):
    """Pictures of a cube somewhere on the table, and where it is."""
    rng, studio = np.random.default_rng(seed), Studio(1, seed)
    pictures, places, turns = np.zeros((count, 3, HEIGHT, WIDTH), np.uint8), np.zeros((count, 2)), np.zeros((count, 2))
    q = np.zeros(studio.model.nq)
    for i in range(count):
        reach, side, yaw = rng.uniform(0.09, 0.138), rng.uniform(-1, 1), rng.uniform(-math.pi, math.pi)
        q[:7] = (ASIDE if rng.random() < 0.6 else READY) + rng.normal(0, 0.12, 7)
        q[7:14] = reach * math.cos(side), reach * math.sin(side), LEVEL, math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)
        studio.restyle(0, q[7:9])
        pictures[i], places[i], turns[i] = studio.picture(0, q), q[7:9], (math.cos(4 * yaw), math.sin(4 * yaw))
    return [torch.from_numpy(x).to(DEVICE) for x in (pictures, places.astype(np.float32), turns.astype(np.float32))]


def judge(eyes, pictures, places, turns):
    eyes.eval()
    with torch.no_grad():
        found, turn, doubt = (torch.cat(x) for x in zip(*(eyes(p) for p in pictures.split(100))))
    away = 1000 * (found - places).norm(dim=1)
    twist = torch.atan2(turn[:, 1] * turns[:, 0] - turn[:, 0] * turns[:, 1], (turn * turns).sum(1)).abs() / 4 * 180 / math.pi
    sure = doubt < 0.004
    near = (away < 5).float()
    return (f"{away.median():.1f} mm and {twist.median():.1f}° off, {near.mean():.0%} within 5 mm. "
            f"Sure about {sure.float().mean():.0%}, of those {near[sure].mean():.1%} are")


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--minutes", type=float, default=25)
    options.add_argument("--pictures", type=int, default=16000)
    options.add_argument("--save", default=str(Path(__file__).parents[1] / "policies/eyes.pt"))
    options = options.parse_args()

    torch.manual_seed(0)
    torch.set_default_device(DEVICE)
    test, (pictures, places, turns) = scenes(1000, 1), scenes(options.pictures, 0)
    print(f"{options.pictures} pictures", flush=True)
    eyes = Eyes()
    optimiser = torch.optim.AdamW(eyes.parameters(), lr=3e-3, weight_decay=1e-3)
    start, step = time.time(), 0
    while (done := (time.time() - start) / (60 * options.minutes)) < 1:
        optimiser.param_groups[0]["lr"] = 3e-3 * min(1, step / 100 + 0.05) * 0.5 * (1 + math.cos(math.pi * done))
        i = torch.randint(0, len(pictures), (64,))
        shown = pictures[i].float() * (0.7 + 0.6 * torch.rand(64, 1, 1, 1)) + 40 * (torch.rand(64, 3, 1, 1) - 0.5)
        found, turn, doubt = eyes(shown.clamp(0, 255))
        away = ((found - places[i]) ** 2).sum(1).add(1e-8).sqrt()
        loss = (away / doubt + doubt.log()).mean() + 20 * away.mean() + 0.5 * ((turn - turns[i]) ** 2).mean()
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
        step += 1
        if step % 250 == 0:
            print(f"{(time.time() - start) / 60:5.1f} min  step {step}  {judge(eyes, *test)}", flush=True)
            eyes.train()
            torch.save(eyes.state_dict(), options.save)
    print(judge(eyes, *test))
    torch.save(eyes.state_dict(), options.save)


if __name__ == "__main__":
    main()
