"""Finds coloured 15 mm cubes on the table and tells the arm: python vision/cubes.py

First the webcam has to learn where the table is. Start python vision/cubes.py --learn, then build/spots.
Do it again whenever the webcam moves.

With --network, a network from learning/eyes.py does the looking. It finds one cube, of any colour, in any light."""
import math
import socket
import sys
from pathlib import Path

import cv2
import numpy as np

import link

FILE = Path(__file__).parent / "models/camera.npz"
CUBE = 0.015
HEIGHT, WIDTH, FAR, LEFT, SPAN = 96, 128, 0.175, 0.12, 0.24  # the straightened picture: pixels and metres
COLOURS = {"red": 0, "orange": 13, "yellow": 27, "green": 60, "blue": 108, "purple": 145}  # OpenCV hues, 0 to 180


class Camera:
    """Goes from the table to the picture and back. Points are on the plane through the middle of the cubes."""

    def __init__(self, matrix, turn, move):
        self.matrix, self.turn, self.move = matrix, turn, move
        flat = matrix @ np.column_stack([cv2.Rodrigues(turn)[0][:, :2], move])
        self.back = np.linalg.inv(flat)

    @classmethod
    def load(cls):
        if not FILE.exists():
            raise SystemExit("The webcam doesn't know the table yet. Run python vision/cubes.py --learn first.")
        return cls(**np.load(FILE))

    @classmethod
    def learn(cls, table, picture, size):
        """From points on the table and where they showed up."""
        width, height = size
        guess = np.array([[1.2 * width, 0, width / 2], [0, 1.2 * width, height / 2], [0, 0, 1.0]])
        points = np.column_stack([table, np.zeros(len(table))]).astype(np.float32)
        fixed = (cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_PRINCIPAL_POINT | cv2.CALIB_FIX_ASPECT_RATIO | cv2.CALIB_ZERO_TANGENT_DIST
                 | cv2.CALIB_FIX_K1 | cv2.CALIB_FIX_K2 | cv2.CALIB_FIX_K3)
        error, matrix, _, turn, move = cv2.calibrateCamera([points], [np.float32(picture)], size, guess, None, flags=fixed)
        return cls(matrix, turn[0], move[0]), error

    def picture(self, points):
        return cv2.projectPoints(np.float64(points), self.turn, self.move, self.matrix, None)[0][:, 0]

    def table(self, pixels):
        p = np.column_stack([pixels, np.ones(len(pixels))]) @ self.back.T
        return p[:, :2] / p[:, 2:]

    def straighten(self, frame, zoom=1):
        """The table as if seen from right above, like in learning/studio.py."""
        scale = 4 * WIDTH / SPAN
        above = np.array([[0, -scale, scale * LEFT], [-scale, 0, scale * FAR], [0, 0, 1]]) @ self.back
        big = cv2.warpPerspective(frame, above, (4 * WIDTH, 4 * HEIGHT))
        return cv2.cvtColor(cv2.resize(big, (zoom * WIDTH, zoom * HEIGHT), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)


def outline(camera, x, y, yaw):
    """What a cube looks like in the picture."""
    c, s, h = math.cos(yaw), math.sin(yaw), CUBE / 2
    corners = [(x + c * a - s * b, y + s * a + c * b, z) for a in (-h, h) for b in (-h, h) for z in (-h, h)]
    return cv2.convexHull(np.float32(camera.picture(corners)))


def find(camera, frame, allowed):
    """(colour, x, y, yaw, outline) of every cube on the table."""
    hue, colourful, bright = cv2.split(cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2HSV))
    away = np.abs((hue[..., None] - np.array(list(COLOURS.values())) + 90.0) % 180 - 90)
    nearest = np.where((colourful > 110) & (bright > 60) & allowed, away.argmin(2), -1)
    for c, colour in enumerate(COLOURS):
        count, blobs, stats, middles = cv2.connectedComponentsWithStats((nearest == c).astype(np.uint8))
        for k in range(1, count):
            x, y = camera.table(middles[k:k + 1])[0]
            if not 0.5 < stats[k, cv2.CC_STAT_AREA] / cv2.contourArea(outline(camera, x, y, 0.4)) < 1.6:
                continue
            left, top, width, height = stats[k, :4]
            blob = (blobs[top:top + height, left:left + width] == k).astype(np.uint8)

            def overlap(yaw):
                drawn = cv2.fillConvexPoly(np.zeros_like(blob), (outline(camera, x, y, yaw) - (left, top)).round().astype(int), 1)
                return (drawn & blob).sum() / (drawn | blob).sum()

            yaw = max(np.radians(np.arange(-45, 45, 3)), key=overlap)
            yield colour, float(x), float(y), float(yaw), outline(camera, x, y, yaw)


class Network:
    def __init__(self):
        import torch
        folder = Path(__file__).resolve().parents[1]
        sys.path.append(str(folder / "learning"))
        from eyes import Eyes
        self.torch, self.eyes = torch, Eyes().eval()
        self.eyes.load_state_dict(torch.load(folder / "policies/eyes.pt", map_location="cpu"))

    def find(self, camera, frame):
        picture = self.torch.from_numpy(camera.straighten(frame).transpose(2, 0, 1).copy())[None]
        with self.torch.no_grad():
            (x, y), (c, s), doubt = (out[0].tolist() for out in self.eyes(picture))
        yaw = math.atan2(s, c) / 4
        if doubt < 0.004:
            yield "cube", x, y, yaw, outline(camera, x, y, yaw)


def learn(options):
    ears = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ears.bind(("127.0.0.1", 5006))
    ears.setblocking(False)
    empty, table, picture = None, [], []
    print("Now start build/spots.")
    for frame in link.frames(options.camera, options.blind):
        try:
            what, *numbers = ears.recv(200).decode().split()
        except BlockingIOError:
            continue
        colours = cv2.cvtColor(cv2.GaussianBlur(frame, (7, 7), 0), cv2.COLOR_BGR2LAB).astype(int)
        if what == "empty":
            empty = colours
        elif what == "spot" and empty is not None:
            changed = (np.abs(colours - empty)[:, :, 1:].sum(2) > 25).astype(np.uint8)
            _, _, stats, middles = cv2.connectedComponentsWithStats(changed)
            best = 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
            table.append([float(n) for n in numbers[:2]])
            picture.append(middles[best])
            print(f"  spot {len(table)}: {stats[best, cv2.CC_STAT_AREA]} pixels")
        elif what == "done":
            break
    camera, error = Camera.learn(np.array(table), np.array(picture), frame.shape[1::-1])
    FILE.parent.mkdir(exist_ok=True)
    np.savez(FILE, matrix=camera.matrix, turn=camera.turn, move=camera.move)
    away = np.linalg.norm(camera.table(np.array(picture)) - table, axis=1) * 1000
    print(f"Learned. The spots are {away.mean():.1f} mm off on average, {away.max():.1f} mm at worst.")


def watch(options):
    camera, allowed = Camera.load(), None
    network = Network() if options.network else None
    for frame in link.frames(options.camera, options.blind):
        if allowed is None:
            pixels = np.stack(np.meshgrid(np.arange(frame.shape[1]), np.arange(frame.shape[0])), 2).reshape(-1, 2)
            x, y = camera.table(pixels).T
            reach = np.hypot(x, y)
            allowed = ((reach > 0.075) & (reach < 0.155) & (x > 0)).reshape(frame.shape[:2])
        cubes = list(network.find(camera, frame) if network else find(camera, frame, allowed))
        link.tell("cubes", *(word for cube in cubes for word in cube[:4]))
        for colour, x, y, _, shape in cubes:
            cv2.polylines(frame, [shape.astype(int)], True, (255, 255, 255), 2)
            label = f"{colour} {x * 1000:.0f} {y * 1000:.0f}"
            cv2.putText(frame, label, shape[0, 0].astype(int) + (0, 40), 0, 0.5, (40, 40, 40), 1, cv2.LINE_AA)


if __name__ == "__main__":
    parser = link.options(__doc__)
    parser.add_argument("--learn", action="store_true", help="learn where the table is")
    parser.add_argument("--network", action="store_true", help="look with the trained network")
    options = parser.parse_args()
    learn(options) if options.learn else watch(options)
