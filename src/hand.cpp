#include "hand.h"

#include <algorithm>
#include <cmath>

namespace {
constexpr double kAbove = 0.05;
constexpr double kAside = -0.004;  // keeps the fixed finger off the thing until the hand is down

Pose beside(double x, double y, double z, double yaw) {
  return above_table(x - kAside * std::sin(yaw), y + kAside * std::cos(yaw), z, yaw);
}
}  // namespace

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

void Hand::take(double x, double y, double z, double yaw) {
  swing(beside(x, y, z + kAbove, yaw), 0.9);
  grip(kOpen, 0.1);
  slide(beside(x, y, z, yaw), 0.7);
  slide(above_table(x, y, z, yaw), 0.2);
  grip(kClosed, 0.4);
  slide(above_table(x, y, z + kAbove, yaw), 0.6);
}

void Hand::put(double x, double y, double z, double yaw) {
  swing(above_table(x, y, z + kAbove, yaw), 0.9);
  slide(above_table(x, y, z, yaw), 0.8);
  grip(kLoose, 0.4);
  slide(beside(x, y, z, yaw), 0.2);
  slide(beside(x, y, z + kAbove, yaw), 0.6);
}
