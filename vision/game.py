"""Rock, paper, scissors against the arm. Start build/friend first, then python vision/game.py

Hold your hand up in front of the webcam. The arm swings three times, then both show. Closed is rock,
open is paper, half open is scissors. It takes winning and losing personally."""
import random
import time

import cv2
import numpy as np

import link
from hands import WRIST, Hands

SIGNS = ["rock", "paper", "scissors"]
SWING = 2.4  # seconds until the arm shows its sign


def read(joints):
    """Which sign a hand makes: how many fingers are straight?"""
    far = lambda joint: np.linalg.norm(joints[joint] - joints[WRIST])
    straight = [far(tip) > 1.15 * far(tip - 2) for tip in (8, 12, 16, 20)]
    if straight == [True, True, False, False]:
        return "scissors"
    return "paper" if sum(straight) >= 3 else "rock"


options = link.options(__doc__).parse_args()
hands, arm, shown, start, score = Hands(), None, [], 0.0, [0, 0]
for frame in link.frames(options.camera, options.blind):
    found, now = hands.find(frame), time.time()
    if arm is None and found is not None and now > start + 7:
        arm, start, shown = random.choice(SIGNS), now, []
        link.tell("do", "play", arm)
    if arm is not None and SWING < now - start < SWING + 0.7 and found is not None:
        shown.append(read(found[0]))
    if arm is not None and now - start > SWING + 0.7:
        you = max(set(shown), key=shown.count) if shown else None
        if you is None:
            print("I didn't see your hand.")
        elif you == arm:
            print(f"Both {arm}.")
            link.tell("mood", "playful")
        else:
            won = SIGNS[SIGNS.index(you) - 2] == arm  # the next sign beats this one
            score[won] += 1
            print(f"You {you}, me {arm}. {'I win' if won else 'You win'}! {score[1]} to {score[0]} for me.")
            link.tell("mood", random.choice(["proud", "happy", "dancing"] if won else ["sad", "angry", "shy"]))
        arm = None
    cv2.putText(frame, f"me {score[1]}  you {score[0]}", (20, 40), 0, 1, (60, 160, 250), 2, cv2.LINE_AA)
