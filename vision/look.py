"""The arm looks at your face. Start build/alive first, then python vision/look.py

Put the webcam next to the arm, facing you like the arm does. If it's further away, say where it is from
the middle of the base: --at forward left up, in metres."""
import math

import cv2
import numpy as np

import link

FACE = 0.15   # metres across
WIDTH = 60    # degrees a webcam sees from side to side

parser = link.options(__doc__)
parser.add_argument("--at", type=float, nargs=3, default=(0.0, 0.0, 0.2))
options = parser.parse_args()

finder = cv2.FaceDetectorYN.create(link.model("face_detection_yunet/face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.7)
for frame in link.frames(options.camera, options.blind):
    height, width = frame.shape[:2]
    finder.setInputSize((width, height))
    faces = finder.detect(frame)[1]
    if faces is None:
        continue
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])[:4]
    focal = width / 2 / math.tan(math.radians(WIDTH / 2))
    forward = focal * FACE / w
    face = np.array([forward, (width / 2 - x - w / 2) * forward / focal, (height / 2 - y - h / 2) * forward / focal])
    face += options.at - np.array([0.0, 0.0, 0.17])  # seen from the head of the arm
    link.tell("look", math.atan2(face[1], face[0]), math.atan2(face[2], math.hypot(*face[:2])))
    cv2.rectangle(frame, (int(x), int(y)), (int(x + w), int(y + h)), (60, 160, 250), 2)
