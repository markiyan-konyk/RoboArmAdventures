"""One policy for any broken body: python adapt.py

The arm has to bring its hand to a point in the picture of a webcam that stands anywhere. Every attempt is a new
body: crooked horns, longer or shorter bones, servos that are dead or die halfway. A recurrent policy finds out how
its body works while it moves. The simulation is plain geometry, so it learns by differentiating through it."""
import argparse
import copy
import math
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

import network
from sim import HOME, load

STEPS, SPEED = 90, 0.10          # decisions per attempt, 60 ms each, and radians per decision
SEEN = 6 + 6 + 6 + 1
HIDDEN = 64

MODEL = load("scene.xml")
BONES = torch.tensor(np.array([MODEL.body(MODEL.jnt_bodyid[j]).pos for j in range(6)] + [MODEL.site("tip").pos])).float()
AXES = [tuple(MODEL.jnt_axis[j]) for j in range(6)]
LOWEST, HIGHEST = torch.tensor(MODEL.jnt_range[:6].T.copy()).float()
REST = torch.tensor(HOME[:6]).float()


class Policy(nn.Module):
    """Sees where the hand and the goal are in the picture, and what it did. Says how to move the joints."""

    def __init__(self, memory=True):
        super().__init__()
        self.eyes = nn.Sequential(nn.Linear(SEEN, HIDDEN), nn.ELU())
        self.memory = nn.GRUCell(HIDDEN, HIDDEN) if memory else None
        self.hands = nn.Linear(HIDDEN, 6)
        nn.init.normal_(self.hands.weight, std=0.01)
        nn.init.zeros_(self.hands.bias)

    def forward(self, seen, state):
        x = self.eyes(seen)
        if self.memory is not None:
            x = state = self.memory(x, state)
        return torch.tanh(self.hands(x)), state


def turn(axis, angle):
    s, c, o, i = angle.sin(), angle.cos(), torch.zeros_like(angle), torch.ones_like(angle)
    x, y, z = axis
    rows = [c, -z * s, o, z * s, c, o, o, o, i] if z else [c, o, y * s, o, i, o, -y * s, o, c] if y else [i, o, o, o, c, -x * s, o, x * s, c]
    return torch.stack(rows, -1).view(-1, 3, 3)


class Bodies:
    """A batch of arms, each broken in its own way, and a webcam in front of each."""

    def __init__(self, count, crooked=15.0, stretch=0.35, dead=(0.45, 0.35, 0.2), later=0.5):
        """`dead` are the chances of 0, 1 and 2 dead servos, `later` the chance that they die on the way."""
        self.count = count
        between = lambda low, high, *shape: low + (high - low) * torch.rand(count, *shape)
        self.offset = math.radians(crooked) * between(-1, 1, 6) * (torch.rand(count, 1) < 0.8)
        self.bones = BONES * between(1 - 0.5 * stretch, 1 + stretch, 7, 1)
        self.home = REST + between(-0.25, 0.25, 6)
        dying = torch.rand(count, 6).argsort(1) < torch.multinomial(torch.tensor(dead), count, replacement=True)[:, None]
        when = torch.where(torch.rand(count, 1) < later, torch.randint(5, STEPS - 20, (count, 1)), 0)
        self.alive = torch.where(dying, when, STEPS + 1)

        side, up, far = between(-0.9, 0.9), between(0.15, 1.0), between(0.35, 0.7)
        eye = torch.stack([far * up.cos() * side.cos(), far * up.cos() * side.sin(), far * up.sin()], 1) + torch.tensor([0.05, 0, 0.08])
        ahead = nn.functional.normalize(torch.tensor([0.08, 0, 0.1]) + between(-0.03, 0.03, 3) - eye, dim=1)
        right = nn.functional.normalize(torch.linalg.cross(ahead, torch.tensor([0, 0, 1.0]).expand_as(ahead)), dim=1)
        self.eye, self.view = eye, torch.stack([right, torch.linalg.cross(right, ahead), ahead], 1)
        self.focal = between(1.8, 3.0)
        self.lag = torch.randint(1, 4, (count,))

    def tip(self, q):
        position, rotation = torch.zeros(self.count, 3), torch.eye(3).expand(self.count, 3, 3)
        for j in range(6):
            position = position + (rotation @ self.bones[:, j, :, None])[..., 0]
            rotation = rotation @ turn(AXES[j], q[:, j] + self.offset[:, j])
        return position + (rotation @ self.bones[:, 6, :, None])[..., 0]

    def picture(self, point):
        """Where a point shows up, in half heights of the picture from its middle."""
        p = (self.view @ (point - self.eye)[..., None])[..., 0]
        return self.focal[:, None] * p[:, :2] / p[:, 2:].clamp_min(0.05)

    def healthy(self):
        """The arm as it was designed, in front of the same webcam."""
        arm = copy.copy(self)
        arm.offset, arm.bones = torch.zeros(self.count, 6), BONES.expand(self.count, 7, 3)
        return arm

    def goal(self, stuck, dying):
        """Somewhere this body can still reach, in the picture: the best of a few random poses."""
        best, height = None, None
        for _ in range(6):
            q = LOWEST + (HIGHEST - LOWEST) * torch.rand(self.count, 6)
            q = torch.where(dying, stuck, 0.35 * q + 0.65 * self.home)
            q = torch.where(dying, stuck, self.home + (q - self.home) * 1.4).clamp(LOWEST, HIGHEST)
            tip = self.tip(q)
            score = (tip[:, 2] - 0.06).clamp_max(0) + (tip[:, 0] - 0.04).clamp_max(0)
            better = torch.ones(self.count, dtype=bool) if best is None else score > height
            best = tip if best is None else torch.where(better[:, None], tip, best)
            height = score if height is None else torch.where(better, score, height)
        return self.picture(best)


def attempt(policy, bodies, noise=0.01):
    """Plays one attempt with every body. Returns the distance to the goal over time, and everything it shouldn't do."""
    n = bodies.count
    command, q = bodies.home.clone(), bodies.home.clone()
    action, state = torch.zeros(n, 6), torch.zeros(n, HIDDEN)
    past = [bodies.picture(bodies.tip(q)).detach()] * 4
    dying, stuck = bodies.alive <= STEPS, q
    change = torch.randint(25, 45, (n,))
    first, second = bodies.goal(stuck, dying & (bodies.alive == 0)), None
    distance, cost = [], 0.0
    for t in range(STEPS):
        if t == 25:
            second = bodies.goal(q.detach(), dying & (bodies.alive <= 25))
        goal = first if second is None else torch.where((t >= change)[:, None], second, first)
        seen = torch.stack(past[-4:])[3 - bodies.lag, torch.arange(n)] + noise * torch.randn(n, 2)
        x = torch.cat([seen, goal, goal - seen, command - REST, action, torch.full((n, 1), t / STEPS)], 1)
        before = action
        action, state = policy(x, state)
        command = command + SPEED * action
        command = command + (command.clamp(LOWEST, HIGHEST) - command).detach()
        works = t < bodies.alive
        q = torch.where(works, q + 0.7 * (command - q), q)
        tip = bodies.tip(q)
        now = bodies.picture(tip)
        past.append(now)
        distance.append((now - goal).norm(dim=1))
        cost = cost + 0.02 * ((action - before) ** 2).mean() + 20 * (0.035 - tip[:, 2]).clamp_min(0).mean()
    return torch.stack(distance), cost / STEPS


def save(policy, path):
    torch.save(policy.state_dict(), Path(path).with_suffix(".pt"))
    if policy.memory is not None:
        network.save_recurrent(policy.eyes[0], policy.memory, policy.hands, path)


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--minutes", type=float, default=20)
    options.add_argument("--blind", action="store_true", help="train one without memory, to compare")
    options.add_argument("--save", default=str(Path(__file__).parents[1] / "policies/adapt.net"))
    options = options.parse_args()

    torch.manual_seed(0)
    policy = Policy(memory=not options.blind)
    optimiser = torch.optim.Adam(policy.parameters(), lr=2e-3)
    start, step, recent = time.time(), 0, []
    while (done := (time.time() - start) / (60 * options.minutes)) < 1:
        optimiser.param_groups[0]["lr"] = 2e-3 * min(1, step / 50 + 0.1) * (0.5 + 0.5 * math.cos(math.pi * done))
        distance, cost = attempt(policy, Bodies(256))
        loss = (distance**2 + 0.01).sqrt().mean() + 0.5 * distance[-15:].mean() + cost
        optimiser.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(policy.parameters(), 0.5)
        optimiser.step()
        step += 1
        recent.append(distance[-10:].detach().median().item())
        if step % 50 == 0:
            print(f"{(time.time() - start) / 60:5.1f} min  step {step}  loss {loss.item():.3f}  ends {np.mean(recent[-50:]):.3f} away", flush=True)
            save(policy, options.save)
    save(policy, options.save)


if __name__ == "__main__":
    main()
