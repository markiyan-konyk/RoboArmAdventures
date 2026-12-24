#include "creature.h"

#include <algorithm>
#include <cmath>

namespace {
constexpr std::array<double, 3> kHead = {0.08, 0, 0.165};  // where the hand rests
constexpr double kNod = 0.25;                              // looking down a little
constexpr double kQuickest = 4 * kDeg;                     // for a joint, in one tick
constexpr double kBeak = 0.07, kFloor = 0.035;             // length of the fingers, and how close they get to the table

// The pose of the hand for a motion, turned towards what it looks at.
Pose pose(const Mood::Motion& motion, double yaw, double pitch) {
  double axis[3] = {motion[3], motion[4], motion[5]}, quat[4], move[9], rest[9], turn[9], around[9];
  const double angle = mju_normalize3(axis);
  mju_axisAngle2Quat(quat, axis, angle);
  mju_quat2Mat(move, quat);
  const double down[3] = {0, kNod - pitch, 0}, left[3] = {0, 0, yaw};
  mju_euler2Quat(quat, down, "xyz");
  mju_quat2Mat(rest, quat);
  mju_euler2Quat(quat, left, "xyz");
  mju_quat2Mat(around, quat);
  mju_mulMatMat(turn, move, rest, 3, 3, 3);

  Pose hand;
  const double place[3] = {kHead[0] + motion[0], kHead[1] + motion[1], kHead[2] + motion[2]};
  mju_mulMatVec3(hand.position.data(), around, place);
  mju_mulMatMat(hand.rotation.data(), around, turn, 3, 3, 3);
  hand.position[2] += std::max(0.0, kFloor - hand.position[2] - kBeak * hand.rotation[6]);
  return hand;
}

// Googly eyes, only in the simulation. The real arm deserves some too.
std::vector<Mark> eyes(const Arm& arm) {
  const double* at = arm.site("camera");
  const double* r = arm.data->site_xmat + 3 * (at - arm.data->site_xpos);
  const auto spot = [&](double x, double y, double z) {
    std::array<double, 3> p;
    for (int i = 0; i < 3; i++) p[i] = at[i] + r[3 * i] * x + r[3 * i + 1] * y + r[3 * i + 2] * z;
    return p;
  };
  std::vector<Mark> marks;
  for (double side : {-0.011, 0.011}) {
    const auto ball = spot(0.004, side, 0.02), pupil = spot(0.0095, side, 0.0225);
    marks.push_back({ball, ball, 0.0095, {1, 1, 1, 1}});
    marks.push_back({pupil, pupil, 0.0048, {0.08f, 0.08f, 0.1f, 1}});
  }
  return marks;
}
}  // namespace

Creature::Creature(Arm& arm) : arm_(arm), ik_(arm.model, "camera"), mood_(POLICY_DIR "moods.net") {}

void Creature::wake() {
  q_ = degrees({0, 105, -80, 0, -30, 0, 10});
  for (int i = 0; i < 50; i++) ik_.follow(pose({}, 0, 0), q_);
  arm_.move(q_, 1);
}

void Creature::look(double yaw, double pitch) {
  look_yaw_ = std::clamp(yaw, -1.2, 1.2);
  look_pitch_ = std::clamp(pitch, -0.5, 0.5);
  unseen_ = 0;
}

void Creature::live(int mood) {
  if (++unseen_ > 100) look_yaw_ = look_pitch_ = 0;
  yaw_ += 0.08 * (look_yaw_ - yaw_);
  pitch_ += 0.08 * (look_pitch_ - pitch_);
  const Mood::Motion motion = mood_.next(mood);
  const Joints before = q_;
  ik_.follow(pose(motion, yaw_, pitch_), q_, 0.04);
  for (size_t j = 0; j < q_.size(); j++) q_[j] = std::clamp(q_[j], before[j] - kQuickest, before[j] + kQuickest);
  q_[6] = std::clamp(motion[6], 0.0, 0.7);
  arm_.marks = eyes(arm_);
  arm_.step(q_);
}
