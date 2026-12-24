// The hand goes where the programs in vision/ tell it to.
#include <algorithm>
#include <cmath>
#include "arm.h"
#include "ik.h"
#include "messages.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv);
  Ik ik(arm.model);
  Messages messages;
  std::array<double, 6> goal = {0.13, 0, 0.12, 0.4, 0, 0.35}, now = goal;  // x, y, z, pitch, roll, opening
  Joints q = kHome;
  while (true) {
    for (std::istringstream line; messages.next(line);) {
      std::string what;
      std::array<double, 6> asked;
      line >> what;
      for (double& number : asked) line >> number;
      if (what == "hand" && line) goal = asked;
    }
    for (size_t i = 0; i < now.size(); i++) now[i] += 0.12 * (goal[i] - now[i]);

    const double euler[3] = {std::atan2(now[1], now[0]), now[3], now[4]};
    double quat[4];
    Pose pose{{now[0], now[1], std::max(now[2], 0.004)}, {}};
    mju_euler2Quat(quat, euler, "zyx");
    mju_quat2Mat(pose.rotation.data(), quat);
    ik.follow(pose, q);
    q[6] = now[5];
    arm.step(q);
  }
}
