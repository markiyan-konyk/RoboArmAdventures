#pragma once
#include <vector>
#include <mujoco/mujoco.h>
#include "joints.h"

// Where the fingertips are. The columns of `rotation` are the hand's axes:
// x points out of the hand, y is the way the fingers open.
struct Pose {
  std::array<double, 3> position;
  std::array<double, 9> rotation;
};

// Fingers pointing at the table, opening along `yaw` (0 = to the left).
Pose above_table(double x, double y, double z, double yaw = 0);

// Damped least squares inverse kinematics.
class Ik {
 public:
  explicit Ik(const mjModel* model, const char* site = "tip");
  ~Ik() { mj_deleteData(data_); }
  Ik(const Ik&) = delete;
  Ik& operator=(const Ik&) = delete;

  Pose forward(const Joints& q);

  // Starts from q and moves it to the nearest solution. The gripper stays as it is.
  // With `any_roll`, the hand may turn around the way it points.
  // False if the pose is out of reach. q is then the closest the arm can get.
  bool solve(const Pose& goal, Joints& q, bool any_roll = false);

  // One soft step towards the goal, for motion that has to be smooth more than exact.
  void follow(const Pose& goal, Joints& q, double damping = 0.02) { step(goal, q, false, damping); }

 private:
  bool step(const Pose& goal, Joints& q, bool any_roll, double damping);  // true if it was there already
  bool descend(const Pose& goal, Joints& q, bool any_roll);

  const mjModel* model_;
  mjData* data_;
  int site_;
  std::vector<double> jacobian_;
};
