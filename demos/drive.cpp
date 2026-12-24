// Drive the hand with the keyboard.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "arm.h"
#include "ik.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv);
  Ik ik(arm.model);
  std::puts(
      "W S forward, back    A D left, right    R F up, down\n"
      "arrows tilt, turn    Q E roll           space open, close    H home");
  if (!arm.view) return 1;

  Joints q = arm.q;
  bool open = true;
  bool held = false;
  while (true) {
    const auto axis = [&](int plus, int minus) { return arm.view->pressed(plus) - arm.view->pressed(minus); };
    Pose goal = ik.forward(q);
    const double move = 0.08 * kTick, turn = 1.2 * kTick;
    goal.position[0] += move * axis(GLFW_KEY_W, GLFW_KEY_S);
    goal.position[1] += move * axis(GLFW_KEY_A, GLFW_KEY_D);
    goal.position[2] = std::max(0.003, goal.position[2] + move * axis(GLFW_KEY_R, GLFW_KEY_F));

    // Tilt around the hand's own sideways axis, turn around the vertical, roll around where it points.
    const std::array<double, 9> r = goal.rotation;
    const double spin[3] = {turn * axis(GLFW_KEY_E, GLFW_KEY_Q), -turn * axis(GLFW_KEY_UP, GLFW_KEY_DOWN), 0};
    double rate[3], quat[4], change[9];
    for (int i = 0; i < 3; i++) rate[i] = r[3 * i] * spin[0] + r[3 * i + 1] * spin[1];
    rate[2] += turn * axis(GLFW_KEY_LEFT, GLFW_KEY_RIGHT);
    const double angle = mju_normalize3(rate);
    mju_axisAngle2Quat(quat, rate, angle);
    mju_quat2Mat(change, quat);
    mju_mulMatMat(goal.rotation.data(), change, r.data(), 3, 3, 3);

    Joints next = q;
    if (ik.solve(goal, next)) {
      const Joints before = q;
      for (int j = 0; j < 6; j++) q[j] = std::clamp(next[j], before[j] - 0.05, before[j] + 0.05);
    }
    const bool space = arm.view->pressed(GLFW_KEY_SPACE);
    if (space && !held) open = !open;
    held = space;
    q[6] += std::clamp((open ? 40 * kDeg : 0) - q[6], -0.05, 0.05);

    if (arm.view->pressed(GLFW_KEY_H)) {
      arm.move(kHome, 1.5);
      q = kHome;
    }
    arm.step(q);
  }
}
