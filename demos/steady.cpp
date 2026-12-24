// The fingertips stay on one point while the arm moves around them, like a chicken's head.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include "arm.h"
#include "ik.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv, "table.xml");
  Ik ik(arm.model);
  const double seconds = arm.args.empty() ? 20 : std::atof(arm.args[0].c_str());
  const std::array<double, 3> point = {0.125, 0, 0.055};
  arm.marks.push_back({point, point, 0.004, {0.9f, 0.2f, 0.2f, 1}});

  const auto goal = [&](double t) {
    const double fade = std::min({1.0, t / 2, (seconds - t) / 2});
    const double euler[3] = {fade * 0.34 * std::sin(1.9 * t), 58 * kDeg + fade * 0.23 * std::sin(2.7 * t), fade * 0.34 * std::sin(1.3 * t)};
    double quat[4];
    Pose pose{point, {}};
    mju_euler2Quat(quat, euler, "zyx");
    mju_quat2Mat(pose.rotation.data(), quat);
    return pose;
  };

  Joints q = kHome;
  ik.solve(goal(0), q);
  arm.move(q, 1.5);
  arm.hold(0.5);
  double worst = 0;
  for (double t = 0; t < seconds; t += kTick) {
    ik.solve(goal(t), q);
    arm.step(q);
    worst = std::max(worst, mju_dist3(arm.site("tip"), point.data()));
  }
  std::printf("The simulated tip stayed within %.1f mm.\n", worst * 1000);
  arm.move(kHome, 2);
}
