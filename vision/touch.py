"""The arm brings a cube to wherever you click. Start build/touch first, then python vision/touch.py

Put a bright cube in the gripper and the webcam anywhere in front of the arm. The first click, on the cube,
says what to follow. Every click after that is a goal. Then unplug a servo and click again."""
import cv2
import numpy as np

import link

options = link.options(__doc__).parse_args()
clicks, colour, cube, goal = [], None, None, None
cv2.namedWindow("webcam")
cv2.setMouseCallback("webcam", lambda event, x, y, *_: clicks.append((x, y)) if event == cv2.EVENT_LBUTTONDOWN else None)
for frame in link.frames(options.camera):
    height, width = frame.shape[:2]
    lab = cv2.cvtColor(cv2.GaussianBlur(frame, (7, 7), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    while clicks:
        x, y = clicks.pop(0)
        if colour is None:
            colour, cube = np.median(lab[y - 3:y + 4, x - 3:x + 4].reshape(-1, 3), 0), np.array([x, y])
        else:
            goal = np.array([x, y])
    if colour is None:
        cv2.putText(frame, "click on the cube", (20, 40), 0, 1, (60, 160, 250), 2, cv2.LINE_AA)
        continue

    # The spot of that colour closest to where the cube was.
    away = lab - colour
    same = (np.hypot(away[..., 1], away[..., 2]) < 16) & (np.abs(away[..., 0]) < 70)
    count, _, stats, middles = cv2.connectedComponentsWithStats(same.astype(np.uint8))
    spots = [middles[k] for k in range(1, count) if stats[k, cv2.CC_STAT_AREA] > 60]
    if spots:
        cube = min(spots, key=lambda s: np.linalg.norm(s - cube))
        cv2.circle(frame, cube.astype(int), 12, (255, 255, 255), 2, cv2.LINE_AA)
    if goal is not None:
        cv2.drawMarker(frame, goal.tolist(), (60, 160, 250), cv2.MARKER_CROSS, 24, 2)
        if spots:
            spot = lambda p: (float((2 * p[0] - width) / height), float((height - 2 * p[1]) / height))
            link.tell("touch", *spot(cube), *spot(goal))
