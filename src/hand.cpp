#include "hand.h"

#include <algorithm>
#include <cmath>

void Hand::swing(const Pose& goal, double seconds) {
  Joints q = arm_.q;
  ik_.solve(goal, q);
  arm_.move(q, seconds);
}

void Hand::slide(const Pose& goal, double seconds) {
  const Pose from = pose();
  double turn[9], turn_quat[4], axis[3];
  mju_mulMatMatT(turn, goal.rotation.data(), from.rotation.data(), 3, 3, 3);
  mju_mat2Quat(turn_quat, turn);
  mju_quat2Vel(axis, turn_quat, 1);
  const double angle = mju_normalize3(axis);

  Joints q = arm_.q;
  const int ticks = std::max(1, int(std::lround(seconds / kTick)));
  for (int i = 1; i <= ticks; i++) {
    const double t = double(i) / ticks, k = t * t * (3 - 2 * t);
    Pose now;
    for (int a = 0; a < 3; a++) now.position[a] = from.position[a] + (goal.position[a] - from.position[a]) * k;
    mju_axisAngle2Quat(turn_quat, axis, angle * k);
    mju_quat2Mat(turn, turn_quat);
    mju_mulMatMat(now.rotation.data(), turn, from.rotation.data(), 3, 3, 3);
    ik_.solve(now, q);
    arm_.step(q);
  }
}

void Hand::grip(double angle, double seconds) {
  Joints q = arm_.q;
  q[6] = angle;
  arm_.move(q, seconds);
}
