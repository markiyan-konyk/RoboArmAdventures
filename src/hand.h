#pragma once
#include "arm.h"
#include "ik.h"

// Moves the hand. A pose out of reach is replaced by the closest one the arm can get to.
class Hand {
 public:
  explicit Hand(Arm& arm) : arm_(arm), ik_(arm.model) {}

  void swing(const Pose& goal, double seconds);  // the easy way for the joints
  void slide(const Pose& goal, double seconds);  // in a straight line
  void grip(double angle, double seconds);

  // From above, with the fingertips at x, y, z and opening along yaw.
  void take(double x, double y, double z, double yaw);
  void put(double x, double y, double z, double yaw);

  Pose pose() { return ik_.forward(arm_.q); }

  static constexpr double kOpen = 40 * kDeg, kLoose = 25 * kDeg, kClosed = 7 * kDeg;

 private:
  Arm& arm_;
  Ik ik_;
};
