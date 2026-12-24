"""The arm for training: its kinematics, and many simulations at once."""
import copy
from pathlib import Path

import mujoco
import numpy as np
from mujoco import rollout

ROBOT = Path(__file__).resolve().parents[1] / "robot"
HOME = np.radians([0, 98, -88, 0, -35, 0, 20])
TICK = 0.02  # seconds between commands


def load(scene, timestep=0.004):
    """A scene without the meshes, which only cost time in training."""
    spec = mujoco.MjSpec.from_file(str(ROBOT / scene))
    for geom in list(spec.geoms):
        if geom.type == mujoco.mjtGeom.mjGEOM_MESH:
            spec.delete(geom)
        elif geom.solref[0] > 0:
            geom.solref[0] = max(geom.solref[0], 2 * timestep)
    for mesh in list(spec.meshes):
        spec.delete(mesh)
    spec.option.timestep = timestep
    spec.option.noslip_iterations = 0  # only matters when something is held for long
    return spec.compile()


class Kinematics:
    """Fingertip position and hand rotation for a batch of joint angles."""

    def __init__(self, model):
        self.offsets = [model.body(model.jnt_bodyid[j]).pos.copy() for j in range(6)]
        self.axes = [model.jnt_axis[j].copy() for j in range(6)]
        self.tip = model.site("tip").pos.copy()

    def __call__(self, q):
        rotation = np.broadcast_to(np.eye(3), (len(q), 3, 3))
        position = np.zeros((len(q), 3))
        for j in range(6):
            position = position + rotation @ self.offsets[j]
            rotation = rotation @ turn(self.axes[j], q[:, j])
        return position + rotation @ self.tip, rotation


def turn(axis, angle):
    """Rotation matrices around one axis."""
    x, y, z = axis
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    s, c = np.sin(angle)[:, None, None], np.cos(angle)[:, None, None]
    return np.eye(3) + s * skew + (1 - c) * skew @ skew


class Batch:
    """One simulation per model, all stepped together on every core."""

    def __init__(self, model, count, threads):
        self.models = [copy.copy(model) for _ in range(count)]
        self.datas = [mujoco.MjData(model) for _ in range(threads)]
        self.pool = rollout.Rollout(nthread=threads)
        self.substeps = round(TICK / model.opt.timestep)
        self.nq, self.nv = model.nq, model.nv
        size = mujoco.mj_stateSize(model, mujoco.mjtState.mjSTATE_FULLPHYSICS)
        self.state = np.zeros((count, size))
        self.sensors = np.zeros((count, model.nsensordata))
        self.address = {model.sensor(i).name: slice(a, a + n)
                        for i, (a, n) in enumerate(zip(model.sensor_adr, model.sensor_dim))}

    @property
    def qpos(self):
        return self.state[:, 1:1 + self.nq]

    @property
    def qvel(self):
        return self.state[:, 1 + self.nq:1 + self.nq + self.nv]

    def sense(self, name):
        return self.sensors[:, self.address[name]]

    def step(self, commands):
        """commands: simulations x ticks x joints"""
        control = np.repeat(commands, self.substeps, axis=1)
        states, sensors = self.pool.rollout(self.models, self.datas, self.state, control)
        self.state[:] = states[:, -1]
        self.sensors[:] = sensors[:, -1]
