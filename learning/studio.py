"""Takes pictures of simulated arms. Every picture looks different: other colours, other light, other clutter, and the
webcam somewhere else. They're straightened, as if the table was seen from above (vision/link.py does it to real ones)."""
import os

os.environ.setdefault("MUJOCO_GL", "egl")
import cv2
import mujoco
import numpy as np

from sim import ROBOT

HEIGHT, WIDTH = 96, 128                              # pixels
FAR, LEFT, SPAN, LEVEL = 0.175, 0.12, 0.24, 0.0075   # the part of the table in the picture, in metres
THINGS = 4                                           # clutter around the arm


class Studio:
    """Takes pictures of the simulated arms, each in its own look. With `rivals`, there are other cubes too."""

    def __init__(self, count, seed=0, zoom=1, rivals=0):
        self.rng, self.zoom, self.rivals = np.random.default_rng(seed), zoom, rivals
        spec = mujoco.MjSpec.from_file(str(ROBOT / "pick.xml"))
        for k in range(THINGS + rivals):
            spec.worldbody.add_geom(name=f"thing{k}", type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.01] * 3, pos=[1, 1, 1],
                                    quat=[0.6, 0, 0, 0.8], contype=0, conaffinity=0)
        spec.worldbody.add_camera(name="above", pos=[0.3, 0, 0.4], quat=[0.7071, 0, 0, -0.7071], resolution=[WIDTH, HEIGHT],
                                  focal_length=[0.01, 0.01], sensor_size=[0.01, 0.0075])
        self.model = spec.compile()
        self.model.vis.quality.shadowsize = 1024
        self.model.vis.quality.offsamples = 0
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, zoom * HEIGHT, zoom * WIDTH)
        self.plain = {k: getattr(self.model, k).copy() for k in ("geom_rgba", "geom_pos", "geom_quat", "geom_size", "mat_rgba", "cam_pos",
                                                                 "cam_intrinsic", "light_pos", "light_diffuse")}
        self.looks = [None] * count

    def restyle(self, i, cube):
        """A new look, with the cube to pick at x, y."""
        rng, m = self.rng, self.model
        look = {k: v.copy() for k, v in self.plain.items()}

        # Colours and light.
        for k in range(m.nmat):
            if rng.random() < 0.5:
                look["mat_rgba"][k, :3] = self.vivid() if rng.random() < 0.5 else self.dull()
        look["mat_rgba"][m.mat("table").id, :3] = np.clip(rng.uniform(0.25, 1.1) + rng.normal(0, 0.08, 3), 0, 1)
        look["geom_rgba"][m.geom("block").id, :3] = self.vivid()
        look["light_pos"] += rng.uniform([-0.5, -0.4, -0.3], [0.2, 0.9, 0.5])
        look["light_diffuse"] *= rng.uniform(0.3, 1.5)
        look["ambient"] = rng.uniform(0.25, 0.6)
        look["contrast"], look["bright"], look["tint"] = rng.uniform(0.75, 1.3), rng.uniform(-25, 25), rng.uniform(0.9, 1.1, 3)
        look["noise"], look["soft"] = rng.uniform(0, 8), rng.random() < 0.3

        # Clutter around the arm, and other cubes.
        for k in range(THINGS + self.rivals):
            g, turn, rival = m.geom(f"thing{k}").id, rng.uniform(0, 3), k >= THINGS
            place = self.spot() if rival else rng.uniform([-0.1, -0.25], [0.25, 0.25])
            while np.hypot(*(place - cube)) < 0.04 if rival else np.hypot(*place) < 0.18:
                place = self.spot() if rival else rng.uniform([-0.1, -0.25], [0.25, 0.25])
            look["geom_size"][g] = LEVEL if rival else rng.uniform(0.004, 0.03, 3)
            look["geom_pos"][g] = *place, look["geom_size"][g, 2]
            look["geom_quat"][g] = np.cos(turn), 0, 0, np.sin(turn)
            look["geom_rgba"][g] = *(self.vivid() if rival or rng.random() < 0.3 else self.dull()), 1

        # The webcam, looking straight down with a shifted lens. That's the same as straightening its picture.
        c, side, up, away = m.camera("above").id, rng.uniform(-0.9, 0.9), rng.uniform(0.6, 1.3), rng.uniform(0.35, 0.65)
        eye = np.array([0.08 + away * np.cos(up) * np.cos(side), away * np.cos(up) * np.sin(side), away * np.sin(up)])
        look["cam_pos"][c] = eye
        x, y, z = eye + rng.normal(0, 0.001, 3)  # it doesn't know exactly where it stands
        look["cam_intrinsic"][c] = m.cam_sensorsize[c, 0] / SPAN * np.array(
            [z - LEVEL, z - LEVEL, y - LEFT + SPAN / 2, x - FAR + SPAN * HEIGHT / WIDTH / 2])
        self.looks[i] = look

    def vivid(self):
        hsv = np.uint8([[[self.rng.integers(180), self.rng.integers(170, 256), self.rng.integers(140, 256)]]])
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)[0, 0] / 255

    def dull(self):
        return 0.6 * self.rng.uniform(0, 1) + 0.4 * self.rng.uniform(0, 1, 3)

    def spot(self):
        reach, side = self.rng.uniform(0.095, 0.133), self.rng.uniform(-1, 1)
        return np.array([reach * np.cos(side), reach * np.sin(side)])

    def picture(self, i, qpos):
        m, look = self.model, self.looks[i]
        for k in self.plain:
            getattr(m, k)[:] = look[k]
        m.vis.headlight.ambient[:] = look["ambient"]
        self.data.qpos[:] = qpos
        mujoco.mj_kinematics(m, self.data)
        mujoco.mj_camlight(m, self.data)
        self.renderer.update_scene(self.data, "above")
        picture = self.renderer.render().astype(np.float32)
        if look["soft"]:
            picture = cv2.GaussianBlur(picture, (3, 3), 0)
        picture = ((picture - 128) * look["contrast"] + 128 + look["bright"]) * look["tint"]
        picture += self.rng.normal(0, look["noise"], picture.shape)
        return np.clip(picture, 0, 255).astype(np.uint8).transpose(2, 0, 1)
