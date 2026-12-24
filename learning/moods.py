"""Teaches the arm to move like people in a mood: python moods.py

Flow matching (Lipman et al., 2022): the network learns which way to push random noise so that it turns into the
next 1.3 seconds of motion, given the last 0.6 seconds and the mood. src/mood.cpp runs it."""
import argparse
from fractions import Fraction

import numpy as np
import torch

import network
import people

RATE = Fraction(25, 2)  # frames per second
PAST, FUTURE, CHANNELS = 8, 16, 7
NAMES = {"normal": "calm", "happy": "happy", "sad": "sad", "angry": "angry", "tired": "tired", "proud": "proud",
         "not-confident": "shy", "childish": "playful", "active": "lively", "musical": "musical", "old": "old",
         "giant": "giant", "dance": "dancing"}
MOODS = list(NAMES.values())
INPUTS = CHANNELS * FUTURE + CHANNELS * PAST + 1 + len(MOODS) + 9
HIDDEN = (512, 512, 512)

# From a head to the hand of the arm: metres, radians, and how far the gripper opens.
NEUTRAL = np.array([0, 0, 1.37, 0, 0.1, 0, 0.25])
EXAGGERATE = np.array([0.45, 0.8, 0.55, 0.9, 0.9, 0.9, 1.6])
LIMIT = np.array([0.05, 0.05, 0.05, 0.8, 0.8, 0.9, 0.6])


def retarget(head):
    motion = (head - NEUTRAL) * EXAGGERATE
    motion = LIMIT * np.tanh(motion / LIMIT)
    motion[:, 6] = np.maximum(motion[:, 6], 0)
    return motion


def recordings(folder):
    """(mood, motion) at RATE, and the same again in a mirror."""
    for what, mood, head in people.clips(folder):
        if what in ("kick", "punch", "slash"):
            continue
        name = NAMES.get("dance" if what.startswith("dance") else mood)
        if name is None:
            continue
        motion = retarget(people.smooth(head, 0.12))
        time = np.arange(0, len(motion) - 1, 30 / float(RATE))
        motion = np.stack([np.interp(time, np.arange(len(motion)), c) for c in motion.T], 1)
        yield MOODS.index(name), motion
        yield MOODS.index(name), motion * [1, -1, 1, -1, 1, -1, 1]


def windows(folder):
    """Every piece of motion, its mood and the recording it's from."""
    motions, moods, sources = [], [], []
    for k, (mood, motion) in enumerate(recordings(folder)):
        for start in range(len(motion) - PAST - FUTURE + 1):
            motions.append(motion[start:start + PAST + FUTURE])
            moods.append(mood)
            sources.append(k // 2)  # a recording and its mirror image belong together
    return torch.tensor(np.array(motions)).float(), torch.tensor(moods), torch.tensor(sources)


def inputs(noisy, past, known, mood, time):
    """What the network sees. src/mood.cpp builds the same list."""
    waves = torch.cat([time] + [f(k * torch.pi * time) for k in (1, 2, 4, 8) for f in (torch.sin, torch.cos)], 1)
    return torch.cat([noisy.flatten(1), past.flatten(1) * known, known, mood, waves], 1)


def generate(net, past, known, mood, steps=10, guidance=2.0):
    """Follows the flow from noise to motion, leaning a little extra towards the mood."""
    x = torch.randn(len(mood), FUTURE, CHANNELS)
    for k in range(steps):
        time = torch.full((len(mood), 1), k / steps)
        with_mood = net(inputs(x, past, known, mood, time))
        without = net(inputs(x, past, known, 0 * mood, time))
        x = x + (without + guidance * (with_mood - without)).view_as(x) / steps
    return x


def train(net, motion, mood, minutes):
    import time
    slow = torch.optim.swa_utils.AveragedModel(net, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(0.999))
    optimiser = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-3)
    share = 1.0 / torch.bincount(mood).clamp_min(1)[mood].float() ** 0.7  # rare moods count for more
    start, step, total = time.time(), 0, 0
    while (done := (time.time() - start) / (60 * minutes)) < 1:
        optimiser.param_groups[0]["lr"] = 1e-3 * 0.5 * (1 + np.cos(np.pi * done))
        i = torch.multinomial(share, 512, replacement=True)
        clean, past = motion[i, PAST:], motion[i, :PAST] + 0.02 * torch.randn(512, PAST, CHANNELS)
        known, told = (torch.rand(512, 1) > 0.1).float(), (torch.rand(512, 1) > 0.15).float()
        noise, t = torch.randn_like(clean), torch.rand(512, 1)
        noisy = (1 - t[..., None]) * noise + t[..., None] * clean
        flow = net(inputs(noisy, past, known, torch.eye(len(MOODS))[mood[i]] * told, t))
        loss = ((flow - (clean - noise).flatten(1)) ** 2).mean()
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
        slow.update_parameters(net)
        step, total = step + 1, total + loss.item()
        if step % 1000 == 0:
            print(f"{(time.time() - start) / 60:5.1f} min  step {step}  loss {total / 1000:.3f}", flush=True)
            total = 0
    return slow.module


def judge(net, motion, mood, source):
    """A second network learns to tell the moods apart on recordings of people. How often does it recognise the arm's?"""
    test = source % 5 == 0  # recordings it doesn't get to see
    judge = network.mlp(CHANNELS * FUTURE, len(MOODS), (128, 64), 0.1)
    optimiser = torch.optim.AdamW(judge.parameters(), lr=1e-3, weight_decay=0.05)
    real, train_on = motion[:, PAST:].flatten(1), torch.nonzero(~test)[:, 0]
    for _ in range(3000):
        i = train_on[torch.randint(len(train_on), (256,))]
        loss = torch.nn.functional.cross_entropy(judge(real[i] + 0.1 * torch.randn_like(real[i])), mood[i])
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
    with torch.no_grad():
        i = torch.nonzero(test)[:, 0]
        people = (judge(real[i]).argmax(1) == mood[i]).float().mean()
        told = torch.arange(len(MOODS)).repeat(100)
        one_hot, past, known = torch.eye(len(MOODS))[told], torch.zeros(len(told), PAST, CHANNELS), torch.zeros(len(told), 1)
        for _ in range(3):
            x = generate(net, past, known, one_hot)
            past, known = x[:, -PAST:], torch.ones_like(known)
        guess = judge(x.flatten(1)).argmax(1)
        arm = (guess == told).float()
        print(f"moods recognised: people in new recordings {people:.0%}, arm {arm.mean():.0%}, by chance {1 / len(MOODS):.0%}")
        for k, name in enumerate(MOODS):
            print(f"  {name:8s} {arm[told == k].mean():.0%}")


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--minutes", type=float, default=15)
    options.add_argument("--data", default="people")
    options.add_argument("--save", default=str(people.Path(__file__).parents[1] / "policies/moods.net"))
    options = options.parse_args()

    torch.manual_seed(0)
    motion, mood, source = windows(options.data)
    mean, spread = motion.mean((0, 1)), motion.std((0, 1))
    motion = (motion - mean) / spread
    print(f"{len(motion)} pieces of motion, {len(MOODS)} moods")
    net = train(network.mlp(INPUTS, CHANNELS * FUTURE, HIDDEN), motion, mood, options.minutes)
    judge(net, motion, mood, source)
    network.save(net, options.save, [*mean, *spread])


if __name__ == "__main__":
    main()
