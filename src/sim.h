#pragma once
#include <algorithm>
#include <cmath>
#include <functional>
#include <stdexcept>
#include <mujoco/mujoco.h>
#include "robot.h"

struct Sim : Robot {
  mjModel* m;
  mjData* d;
  std::function<void()> on_step = [] {};

  explicit Sim(const char* scene = ROBOT_DIR "scene.xml") {
    char error[500] = "";
    m = mj_loadXML(scene, nullptr, error, sizeof error);
    if (!m) throw std::runtime_error(error);
    d = mj_makeData(m);
    mj_resetDataKeyframe(m, d, 0);
    mj_forward(m, d);
  }
  ~Sim() override { mj_deleteData(d); mj_deleteModel(m); }
  Sim(const Sim&) = delete;
  Sim& operator=(const Sim&) = delete;

  void move(const Joints& goal, double seconds) override {
    Joints from;
    std::copy_n(d->ctrl, from.size(), from.begin());
    const int steps = std::max(1, int(seconds / m->opt.timestep));
    for (int i = 1; i <= steps; i++) {
      const double k = 0.5 - 0.5 * std::cos(mjPI * i / steps);
      for (size_t j = 0; j < goal.size(); j++) d->ctrl[j] = from[j] + (goal[j] - from[j]) * k;
      mj_step(m, d);
      on_step();
    }
  }
};
