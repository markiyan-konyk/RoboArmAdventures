"""Learns to pick up a cube from webcam pictures alone: python pixels.py --minutes 60

The policy from pick.py knows where the cube is. It teaches a second one that only gets the picture from before it
started, the picture from now and its own commands (DAgger, Ross et al., 2011). Every attempt looks different:
other colours, other light, other clutter, and the webcam somewhere else. The pictures are straightened first, as if
the table was seen from above."""
import argparse
import os
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import cv2
import mujoco
import numpy as np
import torch
from torch import nn

import ppo
from pick import SPEED, STEPS, Pick, features
from sim import HOME, ROBOT

HEIGHT, WIDTH = 96, 128                              # pixels
FAR, LEFT, SPAN, LEVEL = 0.175, 0.12, 0.24, 0.0075   # the part of the table in the picture, in metres
POLICIES = Path(__file__).parents[1] / "policies"


class Eyes(nn.Module):
    """Pictures to actions, by way of 32 points of interest (Levine et al., 2016)."""

    def __init__(self):
        super().__init__()
        sizes = [6, 24, 32, 48, 32]
        self.look = nn.Sequential(*[m for a, b, stride in zip(sizes, sizes[1:], (2, 2, 1, 1))
                                    for m in (nn.Conv2d(a, b, 5 if a == 6 else 3, stride, 1), nn.BatchNorm2d(b), nn.ELU())][:-1])
        self.act = nn.Sequential(nn.Linear(64 + 15, 256), nn.ELU(), nn.Linear(256, 128), nn.ELU(), nn.Linear(128, 7))
        self.cube = nn.Linear(64, 2)  # where the cube was, to help the points find it

    def forward(self, before, now, body):
        x = self.look((torch.cat([before, now], 1).float() / 255 - 0.5) * 2)
        n, c, h, w = x.shape
        weight = (x.flatten(2)).softmax(2).view(n, c, h, w)
        across = (weight.sum(2) * torch.linspace(-1, 1, w)).sum(2)
        down = (weight.sum(3) * torch.linspace(-1, 1, h)).sum(2)
        points = torch.cat([across, down], 1)
        return self.act(torch.cat([points, body], 1)), self.cube(points)


def body(command, previous, time):
    return np.concatenate([command - HOME, previous, time[:, None]], 1)


class Studio:
    """Takes pictures of the simulated arms, each in its own look. With `rivals`, there are other cubes too."""

    def __init__(self, count, seed=0, zoom=1, rivals=0):
        self.rng, self.zoom, self.rivals = np.random.default_rng(seed), zoom, rivals
        self.spec = mujoco.MjSpec.from_file(str(ROBOT / "pick.xml"))
        for k in range(4 + rivals):  # clutter
            self.spec.worldbody.add_geom(name=f"thing{k}", type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.01] * 3, pos=[1, 1, 1],
                                         quat=[0.6, 0, 0, 0.8], contype=0, conaffinity=0)
        self.spec.worldbody.add_camera(name="above", pos=[0.3, 0, 0.4], quat=[0.7071, 0, 0, -0.7071], resolution=[WIDTH, HEIGHT],
                                       focal_length=[0.01, 0.01], sensor_size=[0.01, 0.0075])
        self.model = self.spec.compile()
        self.model.vis.quality.shadowsize = 1024
        self.model.vis.quality.offsamples = 0
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, zoom * HEIGHT, zoom * WIDTH)
        self.start = {k: getattr(self.model, k).copy() for k in ("geom_rgba", "geom_pos", "geom_quat", "geom_size", "mat_rgba", "cam_pos", "cam_intrinsic", "light_pos", "light_diffuse")}
        self.looks = [None] * count

    def restyle(self, i, cube):
        """A new look, with the cube to pick at x, y."""
        rng, m = self.rng, self.model
        look = {k: v.copy() for k, v in self.start.items()}
        colour = lambda: np.append(rng.uniform(0, 1) * np.ones(3) * 0.6 + 0.4 * rng.uniform(0, 1, 3), 1)
        vivid = lambda: np.append(cv2.cvtColor(np.uint8([[[rng.integers(180), rng.integers(170, 256), rng.integers(140, 256)]]]), cv2.COLOR_HSV2RGB)[0, 0] / 255, 1)
        for k in range(m.nmat):
            if rng.random() < 0.5:
                look["mat_rgba"][k] = vivid() if rng.random() < 0.5 else colour()
        look["mat_rgba"][m.mat("table").id] = np.append(np.clip(rng.uniform(0.25, 1.1) + rng.normal(0, 0.08, 3), 0, 1), 1)
        look["geom_rgba"][m.geom("block").id] = vivid()
        for k in range(4):
            g = m.geom(f"thing{k}").id
            place = rng.uniform([-0.1, -0.25], [0.25, 0.25])
            while np.hypot(*place) < 0.18:
                place = rng.uniform([-0.1, -0.25], [0.25, 0.25])
            look["geom_size"][g] = rng.uniform(0.004, 0.03, 3)
            look["geom_pos"][g] = [*place, look["geom_size"][g, 2]]
            turn = rng.uniform(0, 3)
            look["geom_quat"][g] = [np.cos(turn), 0, 0, np.sin(turn)]
            look["geom_rgba"][g] = colour() if rng.random() < 0.7 else vivid()
        for k in range(4, 4 + self.rivals):
            g, turn = m.geom(f"thing{k}").id, rng.uniform(0, 3)
            place = np.array(self.spot())
            while np.hypot(*(place - cube)) < 0.04:
                place = np.array(self.spot())
            look["geom_size"][g] = LEVEL
            look["geom_pos"][g] = [*place, LEVEL]
            look["geom_quat"][g] = [np.cos(turn), 0, 0, np.sin(turn)]
            look["geom_rgba"][g] = vivid()
        look["light_pos"] += rng.uniform([-0.5, -0.4, -0.3], [0.2, 0.9, 0.5])
        look["light_diffuse"] *= rng.uniform(0.3, 1.5)
        look["ambient"] = rng.uniform(0.25, 0.6)
        c, side, up, away = m.camera("above").id, rng.uniform(-0.9, 0.9), rng.uniform(0.6, 1.3), rng.uniform(0.35, 0.65)
        x, y, z = 0.08 + away * np.cos(up) * np.cos(side), away * np.cos(up) * np.sin(side), away * np.sin(up)
        look["cam_pos"][c] = x, y, z
        x, y, z = np.array([x, y, z]) + rng.normal(0, 0.004, 3)  # it doesn't know exactly where it stands
        scale = m.cam_sensorsize[c, 0] / SPAN
        look["cam_intrinsic"][c] = (z - LEVEL) * scale, (z - LEVEL) * scale, scale * (y - LEFT + SPAN / 2), scale * (x - FAR + SPAN * HEIGHT / WIDTH / 2)
        look["tone"] = rng.uniform(0.75, 1.3), rng.uniform(-25, 25), rng.uniform(0.9, 1.1, 3), rng.uniform(0, 8), rng.random() < 0.3
        self.looks[i] = look

    def spot(self):
        reach, side = self.rng.uniform(0.095, 0.133), self.rng.uniform(-1, 1)
        return reach * np.cos(side), reach * np.sin(side)

    def picture(self, i, qpos):
        m, look = self.model, self.looks[i]
        for k, v in look.items():
            if k not in ("tone", "ambient"):
                getattr(m, k)[:] = v
        m.vis.headlight.ambient[:] = look["ambient"]
        self.data.qpos[:] = qpos
        mujoco.mj_kinematics(m, self.data)
        mujoco.mj_camlight(m, self.data)
        self.renderer.update_scene(self.data, "above")
        contrast, bright, tint, noise, soft = look["tone"]
        picture = self.renderer.render().astype(np.float32)
        if soft:
            picture = cv2.GaussianBlur(picture, (3, 3), 0)
        picture = ((picture - 128) * contrast + 128 + bright) * tint + self.rng.normal(0, noise, picture.shape)
        return np.clip(picture, 0, 255).astype(np.uint8).transpose(2, 0, 1)


class Class:
    """The arms practising, and everything they were taught so far."""

    def __init__(self, count, teacher, room=24000, seed=0):
        self.env = Pick(count, seed)
        self.env.progress = 1.0
        self.teacher, self.studio, self.count = teacher, Studio(count, seed), count
        self.env.reset()
        self.env.restart(np.arange(count))
        self.start = self.env.look()
        for i in range(count):
            self.studio.restyle(i, self.start[i, :2])
        self.before = np.stack([self.studio.picture(i, q) for i, q in enumerate(self.env.batch.qpos)])
        self.now = self.before.copy()
        self.room, self.used, self.next = room, 0, 0
        self.pictures = np.zeros((room, 2, 3, HEIGHT, WIDTH), np.uint8)
        self.bodies, self.actions, self.cubes = (np.zeros((room, n), np.float32) for n in (15, 7, 2))
        self.done = []

    def step(self, student, trust):
        env = self.env
        seen = body(env.command, env.previous, env.time / STEPS).astype(np.float32)
        env.sight[:] = env.look()
        tip, rotation = env.kinematics(env.command)
        with torch.no_grad():
            told = self.teacher(torch.from_numpy(features(env.command, tip, rotation, env.sight, env.previous, env.time / STEPS)).float())
            told = told.clamp(-1, 1)
            student.eval()
            tried, _ = student(torch.from_numpy(self.before), torch.from_numpy(self.now), torch.from_numpy(seen))
        where = (self.next + np.arange(self.count)) % self.room
        self.pictures[where, 0], self.pictures[where, 1] = self.before, self.now
        self.bodies[where], self.actions[where], self.cubes[where] = seen, told, 10 * self.start[:, :2]
        self.next, self.used = (self.next + self.count) % self.room, min(self.used + self.count, self.room)

        mine = torch.rand(self.count, 1) < trust
        ending = env.time == STEPS - 1
        env.step(torch.where(mine, tried, told))
        if ending.any():
            self.done += [lifted for lifted, _ in env.finished[-ending.sum():]]
        for i, q in enumerate(env.batch.qpos):
            if ending[i]:
                self.start[i] = env.look()[i]
                self.studio.restyle(i, self.start[i, :2])
            self.now[i] = self.studio.picture(i, q)
            if ending[i]:
                self.before[i] = self.now[i]

    def lesson(self, size=96):
        i = np.random.randint(0, self.used, size)
        pictures = torch.from_numpy(self.pictures[i])
        return pictures[:, 0], pictures[:, 1], *(torch.from_numpy(x[i]) for x in (self.bodies, self.actions, self.cubes))


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--minutes", type=float, default=60)
    options.add_argument("--arms", type=int, default=24)
    options.add_argument("--teacher", default=str(POLICIES / "pick.pt"))
    options.add_argument("--save", default=str(POLICIES / "pixels.pt"))
    options = options.parse_args()

    torch.manual_seed(0)
    agent = ppo.Agent(Pick.seen, Pick.everything, Pick.actions)
    agent.load_state_dict(torch.load(options.teacher))
    student, room = Eyes(), Class(options.arms, agent.policy)
    optimiser = torch.optim.AdamW(student.parameters(), lr=1e-3, weight_decay=1e-4)
    start, step, losses = time.time(), 0, []
    while (done := (time.time() - start) / (60 * options.minutes)) < 1:
        room.step(student, trust=min(1, 3 * done))
        optimiser.param_groups[0]["lr"] = 1e-3 * min(1, 2 * (1 - done) + 0.02)
        student.train()
        for _ in range(2):
            before, now, seen, told, cube = room.lesson()
            action, guess = student(before, now, seen)
            loss = nn.functional.smooth_l1_loss(action, told) + 0.5 * nn.functional.smooth_l1_loss(guess, cube)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
        step += 1
        losses.append([loss.item(), 100 * (guess - cube).norm(dim=1).mean().item()])
        if step % 64 == 0:
            loss, away = np.mean(losses[-64:], 0)
            print(f"{(time.time() - start) / 60:5.1f} min  {step * options.arms} pictures  loss {loss:.4f}  cube {away:.1f} mm off  lifted {np.mean(room.done[-200:] or [0]):.0%}", flush=True)
            torch.save(student.state_dict(), options.save)
    torch.save(student.state_dict(), options.save)


if __name__ == "__main__":
    main()
