"""Turns a photo into lines for the arm to draw: python vision/portrait.py photo.jpg, then build/draw portrait.txt

Without a photo it takes one with the webcam: press space."""
import argparse

import cv2
import numpy as np

import link

parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
parser.add_argument("photo", nargs="?")
parser.add_argument("--save", default="portrait.txt")
parser.add_argument("--camera", default="0")
parser.add_argument("--strokes", type=int, default=70, help="more is finer and slower (default 70)")
SIZE = 400


def snap(camera):
    for frame in link.frames(camera, title="space takes the picture"):
        if cv2.waitKey(1) & 0xFF == ord(" "):
            return frame
    raise SystemExit


def crop(photo):
    """The head and shoulders, or the whole picture if there's no face."""
    height, width = photo.shape[:2]
    finder = cv2.FaceDetectorYN.create(link.model("face_detection_yunet/face_detection_yunet_2023mar.onnx"), "", (width, height), 0.6)
    faces = finder.detect(photo)[1]
    if faces is None:
        side = min(height, width)
        x, y = (width - side) // 2, (height - side) // 2
    else:
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])[:4]
        side = int(min(2.1 * h, height, width))
        x, y = int(np.clip(x + w / 2 - side / 2, 0, width - side)), int(np.clip(y + 0.45 * h - side / 2, 0, height - side))
    return cv2.resize(photo[y:y + side, x:x + side], (SIZE, SIZE), interpolation=cv2.INTER_AREA)


def trace(edges):
    """Follows thin lines pixel by pixel."""
    left = {(x, y) for y, x in np.argwhere(edges)}
    around = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)]
    lines = []
    while left:
        line = [left.pop()]
        for _ in range(2):  # from the first pixel both ways
            while True:
                x, y = line[-1]
                step = next(((x + a, y + b) for a, b in around if (x + a, y + b) in left), None)
                if step is None:
                    break
                left.remove(step)
                line.append(step)
            line.reverse()
        lines.append(np.array(line))
    return lines


def sketch(photo, strokes):
    grey = cv2.createCLAHE(2.0, (4, 4)).apply(cv2.cvtColor(crop(photo), cv2.COLOR_BGR2GRAY))
    soft = cv2.bilateralFilter(grey, 9, 60, 9)
    middle = np.median(soft)
    edges = cv2.Canny(soft, 0.5 * middle, 1.1 * middle, L2gradient=True)
    lines = sorted((l for l in trace(edges) if len(l) > 14), key=len, reverse=True)[:strokes]
    lines = [cv2.approxPolyDP(l.reshape(-1, 1, 2).astype(np.int32), 1.2, False)[:, 0] for l in lines]

    # Always on to the nearest end of a line.
    ordered, pen = [], np.array([0, 0])
    while lines:
        ends = [(np.linalg.norm(l[k] - pen), i, k) for i, l in enumerate(lines) for k in (0, -1)]
        _, i, k = min(ends)
        line = lines.pop(i)
        ordered.append(line if k == 0 else line[::-1])
        pen = ordered[-1][-1]
    return ordered


options = parser.parse_args()
photo = cv2.imread(options.photo) if options.photo else snap(options.camera)
if photo is None:
    raise SystemExit(f"Can't open {options.photo}.")
lines = sketch(photo, options.strokes)
with open(options.save, "w") as file:
    for line in lines:
        file.write(" ".join(f"{x / SIZE:.3f} {1 - y / SIZE:.3f}" for x, y in line) + "\n")
preview = np.full((SIZE, SIZE, 3), 255, np.uint8)
cv2.polylines(preview, [l.reshape(-1, 1, 2) for l in lines], False, (120, 60, 30), 1, cv2.LINE_AA)
cv2.imwrite(options.save + ".png", preview)
print(f"{len(lines)} strokes in {options.save}. Now: build/draw {options.save}")
