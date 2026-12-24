#pragma once
#include "arm.h"
#include "ik.h"

// Moves the fingertips. A pose out of reach is replaced by the closest one the arm can get to.
class Hand {
 public:
  explicit Hand(Arm& arm) : arm_(arm), ik_(arm.model) {}

  void swing(const Pose& goal, double seconds);  // the easy way for the joints
  void slide(const Pose& goal, double seconds);  // in a straight line
  void grip(double angle, double seconds);

  Pose pose() { return ik_.forward(arm_.q); }

 private:
  Arm& arm_;
  Ik ik_;
};
