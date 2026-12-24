#include "picker.h"

#include <algorithm>
#include <cmath>

namespace {
// The same as in learning/pick.py.
constexpr int kSteps = 64, kTicks = 3;
constexpr double kSpeed[7] = {0.08, 0.08, 0.08, 0.08, 0.08, 0.08, 0.12};
constexpr double kCubeHeight = 0.0075;
}  // namespace

Picker::Picker(Arm& arm) : arm_(arm), kinematics_(arm.model), policy_(POLICY_DIR "pick.net") {}

std::array<double, 2> Picker::spot(std::mt19937& random, double side) {
  std::uniform_real_distribution<> reach(0.095, 0.133), turn(-side, side);
  while (true) {
    const double r = reach(random), a = turn(random), x = r * std::cos(a), y = r * std::sin(a);
    if (std::hypot(x - 0.084, std::abs(y) - 0.037) > 0.025) return {x, y};  // clear of the feet of the base
  }
}

void Picker::pick(double x, double y, double yaw) {
  arm_.move(kReady, 1);
  Joints command = kReady;
  std::vector<float> action(7, 0);
  for (int step = 0; step < kSteps; step++) {
    const Pose hand = kinematics_.forward(command);
    const auto& r = hand.rotation;
    const double towards[3] = {x - hand.position[0], y - hand.position[1], kCubeHeight - hand.position[2]};
    const double twist = 4 * (std::atan2(r[4], r[1]) - yaw);

    std::vector<float> seen;
    for (int j = 0; j < 7; j++) seen.push_back(command[j] - kHome[j]);
    for (int i = 0; i < 3; i++) seen.push_back(10 * hand.position[i]);
    for (int i = 0; i < 3; i++) seen.push_back(r[3 * i]);
    for (int i = 0; i < 3; i++) seen.push_back(r[3 * i + 1]);
    for (int i = 0; i < 3; i++) seen.push_back(10 * towards[i]);
    for (int i = 0; i < 3; i++) seen.push_back(10 * (r[i] * towards[0] + r[3 + i] * towards[1] + r[6 + i] * towards[2]));
    seen.push_back(std::cos(twist));
    seen.push_back(std::sin(twist));
    seen.insert(seen.end(), action.begin(), action.end());
    seen.push_back(float(step) / kSteps);

    action = policy_(seen);
    const Joints before = command;
    for (int j = 0; j < 7; j++) {
      action[j] = std::clamp(action[j], -1.f, 1.f);
      command[j] = std::clamp(command[j] + kSpeed[j] * action[j], kLowest[j], kHighest[j]);
    }
    for (int k = 1; k <= kTicks; k++) {
      Joints now;
      for (int j = 0; j < 7; j++) now[j] = before[j] + (command[j] - before[j]) * k / kTicks;
      arm_.step(now);
    }
  }
}
