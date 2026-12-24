// The arm does what the programs in vision/ tell it to:
//   hand x y z pitch roll opening    metres and radians
//   joints base shoulder elbow forearm wrist tool gripper
#include <algorithm>
#include <cmath>
#include "arm.h"
#include "ik.h"
#include "messages.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv, "cubes.xml");
  Ik ik(arm.model);
  Messages messages;
  std::array<double, 6> goal = {0.13, 0, 0.12, 0.4, 0, 0.35}, now = goal;  // x, y, z, pitch, roll, opening
  Joints q = kHome, joints = kHome;
  bool by_joints = false;
  while (true) {
    for (std::istringstream line; messages.next(line);) {
      std::string what;
      line >> what;
      if (what == "hand") {
        by_joints = false;
        for (double& number : goal) line >> number;
      } else if (what == "joints") {
        by_joints = true;
        for (double& number : joints) line >> number;
      }
    }
    if (by_joints) {
      for (size_t j = 0; j < q.size(); j++) q[j] += std::clamp(joints[j] - q[j], -0.04, 0.04);
      arm.step(q);
      continue;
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
