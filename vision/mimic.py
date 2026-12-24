"""The arm copies your hand. Start build/follow first, then python vision/mimic.py

Hold one hand up in front of the webcam, palm towards it. Move it around, tilt it sideways,
pinch to close the gripper. Down low, the gripper points at the table so it can pick things up."""
import math

import cv2
import numpy as np

import link
from hands import INDEX, MIDDLE, PINKY, THUMB, WRIST, Hands

options = link.options(__doc__).parse_args()
hands = Hands()
for frame in link.frames(options.camera, options.blind):
    found = hands.find(frame)
    if found is None:
        continue
    joints, _ = found
    height, width = frame.shape[:2]
    palm = max(np.linalg.norm(joints[MIDDLE] - joints[WRIST]), 1.3 * np.linalg.norm(joints[INDEX - 3] - joints[PINKY]))
    middle = (joints[MIDDLE] + joints[WRIST]) / 2

    side = 1.0 - 2 * middle[0] / width            # 1 is the arm's left
    up = 1.0 - middle[1] / height                 # 0 to 1
    near = np.clip((palm / height - 0.12) / 0.3, 0, 1)
    across = joints[INDEX - 3] - joints[PINKY]    # from the little finger to the index finger
    roll = math.atan2(across[1], abs(across[0])) * np.sign(across[0])
    pinch = np.linalg.norm(joints[THUMB] - joints[INDEX]) / palm

    turn, reach = side * 1.1, 0.10 + 0.06 * near
    z = 0.01 + 0.2 * np.clip((up - 0.2) / 0.6, 0, 1)
    pitch = np.interp(z, [0.05, 0.17], [1.5, 0.1])
    link.tell("hand", reach * math.cos(turn), reach * math.sin(turn), float(z), float(pitch), float(roll),
              float(np.interp(pinch, [0.25, 0.9], [0.0, 0.75])))
    for x, y in joints.astype(int):
        cv2.circle(frame, (int(x), int(y)), 4, (60, 160, 250), -1)
