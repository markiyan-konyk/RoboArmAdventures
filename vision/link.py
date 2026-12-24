"""Shared by the programs in this folder: the webcam, pretrained models, and messages to the arm."""
import argparse
import socket
import time
import urllib.request
from pathlib import Path

import cv2

ZOO = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
SIMULATED = Path("/dev/shm/arm_webcam.ppm")  # drawn by any program started with --webcam

key = -1  # the last one pressed in the window

_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def tell(*words):
    """One line to whichever program is moving the arm."""
    line = " ".join(f"{w:.4f}" if isinstance(w, float) else str(w) for w in words)
    _socket.sendto(line.encode(), ("127.0.0.1", 5005))


def model(path):
    """A pretrained model from the OpenCV zoo, downloaded once."""
    file = Path(__file__).parent / "models" / Path(path).name
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        print(f"Downloading {file.name}")
        urllib.request.urlretrieve(ZOO + path, file)
    return str(file)


def options(description):
    parser = argparse.ArgumentParser(description=description.split("\n")[0])
    parser.add_argument("--camera", default="0", help="webcam number, a picture or video, or sim (default 0)")
    parser.add_argument("--blind", action="store_true", help="no window")
    return parser


def frames(camera, blind=False, title="webcam"):
    """Yields pictures until you press q. Whatever is drawn on them shows up in the window."""
    global key
    capture = None if camera == "sim" else cv2.VideoCapture(int(camera) if camera.isdigit() else camera)
    if camera.isdigit():
        for setting, value in ((cv2.CAP_PROP_FOURCC, cv2.VideoWriter.fourcc(*"MJPG")), (cv2.CAP_PROP_FRAME_WIDTH, 1280),
                               (cv2.CAP_PROP_FRAME_HEIGHT, 720), (cv2.CAP_PROP_BUFFERSIZE, 1)):
            capture.set(setting, value)
    still = None
    while True:
        if capture is None:
            frame = cv2.imread(str(SIMULATED)) if SIMULATED.exists() else None
            time.sleep(0.02)
        else:
            found, frame = capture.read()
            if not found and still is None:
                raise SystemExit(f"No picture from camera {camera}.")
            frame = frame if found else still.copy()
        if frame is None:
            continue
        still = frame.copy()
        yield frame
        if not blind:
            cv2.imshow(title, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                return
