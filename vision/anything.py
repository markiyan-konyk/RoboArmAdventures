"""Finds whatever you name and tells the arm: python vision/anything.py "yellow eraser", then build/pick

A pretrained model finds it in the picture (YOLOE, Wang et al., 2025), and the learned grasp picks it up. The grasp
only knows cubes of 15 mm, so it works best for small things that are about as wide as they are long.
Needs one more package: pip install ultralytics. The webcam has to know the table: python vision/cubes.py --learn."""
from contextlib import chdir
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLOE

import link
from cubes import FILE, Camera

BIGGEST = 0.045  # metres. The gripper doesn't open wider

parser = link.options(__doc__)
parser.add_argument("what", nargs="+", help="what to look for, in a few words")
options = parser.parse_args()
camera = Camera(**np.load(FILE))
with chdir(Path(__file__).parent / "models"):  # where it puts what it downloads
    model = YOLOE("yoloe-26s-seg.pt")
    model.set_classes(options.what)

for frame in link.frames(options.camera, options.blind):
    found = model.predict(frame, conf=0.2, verbose=False)[0]
    things = []
    for shape, kind in zip(found.masks.xy if found.masks else [], found.boxes.cls):
        if len(shape) < 3:
            continue
        (x, y), size, angle = cv2.minAreaRect(camera.table(shape).astype(np.float32))
        if 0.075 < np.hypot(x, y) < 0.15 and x > 0 and min(size) < BIGGEST:
            name = options.what[int(kind)]
            things += [name.replace(" ", "_"), x, y, float(np.radians(angle))]
            cv2.polylines(frame, [shape.astype(int)], True, (255, 255, 255), 2)
            cv2.putText(frame, name, shape[0].astype(int), 0, 0.6, (60, 160, 250), 2, cv2.LINE_AA)
    link.tell("cubes", *things)
