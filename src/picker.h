#pragma once
#include <random>
#include "arm.h"
#include "ik.h"
#include "network.h"

// The learned grasp. It takes a cube from the table and holds it up in front of the arm.
// The policy never feels where the joints are, only what it told them: see docs/pick.md.
class Picker {
 public:
  explicit Picker(Arm& arm);

  void pick(double x, double y, double yaw);  // where the cube is, metres and radians

  // A random place where it can pick, up to `side` radians left or right.
  static std::array<double, 2> spot(std::mt19937& random, double side = 1);

  static constexpr Joints kReady = degrees({0, 98, -88, 0, -35, 0, 40});

 private:
  Arm& arm_;
  Ik kinematics_;
  Network policy_;
};
