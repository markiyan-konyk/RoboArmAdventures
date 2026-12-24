#include "ik.h"

#include <algorithm>
#include <cmath>

namespace {
constexpr int kAxes = 6;             // the gripper doesn't move the hand
constexpr double kArmLength = 0.1;   // metres that one radian of tilt is worth
constexpr double kDamping = 1e-3;
}  // namespace

Pose above_table(double x, double y, double z, double yaw) {
  const double c = std::cos(yaw), s = std::sin(yaw);
  return {{x, y, z}, {0, -s, c, 0, c, s, -1, 0, 0}};
}

Ik::Ik(const mjModel* model, const char* site)
    : model_(model), data_(mj_makeData(model)), site_(mj_name2id(model, mjOBJ_SITE, site)) {}

Pose Ik::forward(const Joints& q) {
  std::copy(q.begin(), q.end(), data_->qpos);
  mj_kinematics(model_, data_);
  mj_comPos(model_, data_);
  Pose pose;
  std::copy_n(data_->site_xpos + 3 * site_, 3, pose.position.begin());
  std::copy_n(data_->site_xmat + 9 * site_, 9, pose.rotation.begin());
  return pose;
}

bool Ik::step(const Pose& goal, Joints& q, bool any_roll, double damping) {
  const Pose now = forward(q);
  double error[6], turn[9], turn_quat[4];
  for (int i = 0; i < 3; i++) error[i] = goal.position[i] - now.position[i];
  mju_mulMatMatT(turn, goal.rotation.data(), now.rotation.data(), 3, 3, 3);
  mju_mat2Quat(turn_quat, turn);
  mju_quat2Vel(error + 3, turn_quat, 1);
  const double x_axis[3] = {now.rotation[0], now.rotation[3], now.rotation[6]};
  if (any_roll) mju_addToScl3(error + 3, x_axis, -mju_dot3(error + 3, x_axis));
  if (mju_norm3(error) < 1e-4 && mju_norm3(error + 3) < 2e-3) return true;
  mju_scl3(error + 3, error + 3, kArmLength);

  jacobian_.resize(6 * model_->nv);
  double *move = jacobian_.data(), *turns = move + 3 * model_->nv;
  mj_jacSite(model_, data_, move, turns, site_);
  double jac[6][kAxes];
  for (int j = 0; j < kAxes; j++) {
    double axis[3] = {turns[j], turns[model_->nv + j], turns[2 * model_->nv + j]};
    if (any_roll) mju_addToScl3(axis, x_axis, -mju_dot3(axis, x_axis));
    for (int i = 0; i < 3; i++) {
      jac[i][j] = move[i * model_->nv + j];
      jac[3 + i][j] = kArmLength * axis[i];
    }
  }

  // Joints that would leave their range stay put, and the others make up for it.
  bool stuck[kAxes] = {};
  double change[kAxes];
  for (int pass = 0; pass < kAxes; pass++) {
    double normal[36], pull[6];
    for (int a = 0; a < 6; a++)
      for (int b = 0; b < 6; b++) {
        normal[6 * a + b] = a == b ? damping * damping : 0;
        for (int j = 0; j < kAxes; j++)
          if (!stuck[j]) normal[6 * a + b] += jac[a][j] * jac[b][j];
      }
    mju_cholFactor(normal, 6, 0);
    mju_cholSolve(pull, normal, error, 6);
    bool again = false;
    double longest = 0;
    for (int j = 0; j < kAxes; j++) {
      change[j] = 0;
      if (stuck[j]) continue;
      for (int a = 0; a < 6; a++) change[j] += jac[a][j] * pull[a];
      longest = std::max(longest, std::abs(change[j]));
    }
    const double scale = std::min(1.0, 0.3 / longest);
    for (int j = 0; j < kAxes; j++) {
      change[j] *= scale;
      if (!stuck[j] && std::clamp(q[j] + change[j], kLowest[j], kHighest[j]) == q[j] && std::abs(change[j]) > 1e-6) again = stuck[j] = true;
    }
    if (!again) break;
  }
  for (int j = 0; j < kAxes; j++) q[j] = std::clamp(q[j] + change[j], kLowest[j], kHighest[j]);
  return false;
}

bool Ik::descend(const Pose& goal, Joints& q, bool any_roll) {
  for (int i = 0; i < 100; i++)
    if (step(goal, q, any_roll, kDamping)) return true;
  return false;
}

bool Ik::solve(const Pose& goal, Joints& q, bool any_roll) {
  const Joints start = q;
  if (descend(goal, q, any_roll)) return true;
  const Joints closest = q;
  const double base = std::clamp(std::atan2(goal.position[1], goal.position[0]), kLowest[0], kHighest[0]);
  for (const Joints& guess : {degrees({0, 60, -60, 0, -80, 0, 0}), degrees({0, 110, -90, 0, -40, 0, 0}), degrees({0, 40, -20, 0, 0, 0, 0})}) {
    q = guess;
    q[0] = base;
    q[6] = start[6];
    if (descend(goal, q, any_roll)) return true;
  }
  q = closest;
  return false;
}
