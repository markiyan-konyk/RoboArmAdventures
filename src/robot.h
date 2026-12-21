#pragma once
#include <array>

// Radians: base, shoulder, elbow, forearm, wrist, tool, gripper.
using Joints = std::array<double, 7>;

// The simulated and the real arm both implement this.
// No position readout: the servos have none.
struct Robot {
  virtual ~Robot() = default;
  virtual void move(const Joints& goal, double seconds) = 0;
};
