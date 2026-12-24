"""Finds a hand and its 21 joints with the MediaPipe models (Zhang et al., 2020), on OpenCV alone."""
import cv2
import numpy as np

import link

WRIST, THUMB, INDEX, MIDDLE, PINKY = 0, 4, 8, 9, 17  # numbers of some joints: tips of the first two, knuckles of the last


class Hands:
    def __init__(self):
        self.palm = cv2.dnn.readNet(link.model("palm_detection_mediapipe/palm_detection_mediapipe_2023feb.onnx"))
        self.joints = cv2.dnn.readNet(link.model("handpose_estimation_mediapipe/handpose_estimation_mediapipe_2023feb.onnx"))
        grids = []
        for cells, repeat in ((24, 2), (12, 6)):
            y, x = np.mgrid[:cells, :cells]
            grids.append(np.repeat(np.stack([x.ravel() + 0.5, y.ravel() + 0.5], 1) / cells, repeat, 0))
        self.anchors = np.concatenate(grids)
        self.last = None

    def find(self, image):
        """The joints in pixels and in metres around the middle of the hand, or None."""
        box = self.around(self.last) if self.last is not None else self.search(image)
        self.last = None
        if box is None:
            return None
        warp = cv2.getAffineTransform(box.astype(np.float32), np.float32([[112, 112], [112, 0], [224, 112]]))
        crop = cv2.cvtColor(cv2.warpAffine(image, warp, (224, 224)), cv2.COLOR_BGR2RGB)
        pixels, sure, _, metres = self.run(self.joints, crop)
        if sure.item() < 0.6:
            return None
        back = cv2.invertAffineTransform(warp)
        self.last = pixels.reshape(21, 3)[:, :2] @ back[:, :2].T + back[:, 2]
        turn = back[:, :2] / np.sqrt(np.linalg.det(back[:, :2]))
        metres = metres.reshape(21, 3).copy()
        metres[:, :2] = metres[:, :2] @ turn.T
        return self.last, metres

    def run(self, net, rgb):
        net.setInput(rgb[None].astype(np.float32) / 255)
        return net.forward(net.getUnconnectedOutLayersNames())

    def search(self, image):
        """A square around the hand: its middle, the middle of its top edge and of its right edge."""
        side = max(image.shape[:2])
        square = cv2.copyMakeBorder(image, 0, side - image.shape[0], 0, side - image.shape[1], cv2.BORDER_CONSTANT)
        boxes, scores = self.run(self.palm, cv2.cvtColor(cv2.resize(square, (192, 192)), cv2.COLOR_BGR2RGB))
        best = scores[0, :, 0].argmax()
        if scores[0, best, 0] < 0.5:
            return None
        points = (boxes[0, best, 4:].reshape(7, 2) / 192 + self.anchors[best]) * side
        return self.square(points[0], points[2], 2.6 * boxes[0, best, 2:4].max() / 192 * side, 0.5)

    def around(self, joints):
        return self.square(joints[WRIST], joints[MIDDLE], 2.0 * np.ptp(joints, axis=0).max(), 0.1)

    @staticmethod
    def square(wrist, knuckle, size, shift):
        up = (knuckle - wrist) / (np.linalg.norm(knuckle - wrist) + 1e-9)
        middle = (wrist + knuckle) / 2 + up * size * shift / 2.6
        return np.stack([middle, middle + up * size / 2, middle + np.array([-up[1], up[0]]) * size / 2])
