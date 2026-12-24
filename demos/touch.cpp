// The arm brings its hand to a point in a webcam picture, however broken it is. It isn't told where the webcam
// stands, how long its bones are or which servos work. It finds out: see docs/adapt.md.
// Keys 1 to 6 break a joint, or mend it. Or name them:  touch shoulder wrist
// With the real arm, run vision/touch.py and click in the picture.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <random>
#include "arm.h"
#include "ik.h"
#include "messages.h"
#include "network.h"

constexpr int kTicks = 3;       // 20 ms ticks per decision
constexpr double kSpeed = 0.1;  // radians per decision
constexpr int kAttempt = 90;    // decisions in an attempt while it learned
constexpr int kGoal = 60;       // decisions until a new goal, in simulation

using Spot = std::array<double, 2>;  // in the picture, in half heights from its middle, right and up

// A pretend webcam in front of the arm, `side` to its left and `up` above it.
class Webcam {
 public:
  Webcam(double side, double up) {
    const double target[3] = {kLook[0], 0, kLook[1]}, vertical[3] = {0, 0, 1};
    const double eye[3] = {target[0] + kFar * std::cos(up) * std::cos(side), kFar * std::cos(up) * std::sin(side),
                           target[2] + kFar * std::sin(up)};
    mju_copy3(eye_, eye);
    mju_sub3(view_ + 6, target, eye);
    mju_normalize3(view_ + 6);
    mju_cross(view_, view_ + 6, vertical);
    mju_normalize3(view_);
    mju_cross(view_ + 3, view_, view_ + 6);
  }
  Spot see(const double* point) const {
    double from_eye[3], p[3];
    mju_sub3(from_eye, point, eye_);
    mju_mulMatVec3(p, view_, from_eye);
    return {kFocal * p[0] / p[2], kFocal * p[1] / p[2]};
  }
  // How far apart two spots are, in metres at the distance of a point.
  double metres(const Spot& a, const Spot& b, const double* point) const {
    return std::hypot(a[0] - b[0], a[1] - b[1]) * mju_dist3(point, eye_) / kFocal;
  }

  static constexpr double kLook[2] = {0.08, 0.1}, kFar = 0.5, kFocal = 2.3;

 private:
  double eye_[3], view_[9];
};

int main(int argc, char** argv) {
  Arm arm(argc, argv, "table.xml");
  Recurrent policy(POLICY_DIR "adapt.net");
  Messages messages;
  std::mt19937 random(std::random_device{}());
  int goals = 1000000;
  std::vector<int> breaks;
  for (const std::string& word : arm.args) {
    const auto joint = std::find(std::begin(kNames), std::end(kNames), word);
    if (joint != std::end(kNames))
      breaks.push_back(int(joint - kNames));
    else
      goals = std::stoi(word);
  }
  const double side = std::uniform_real_distribution<>(-0.8, 0.8)(random), up = std::uniform_real_distribution<>(0.3, 0.9)(random);
  const Webcam webcam(side, up);
  arm.model->vis.global.fovy = 38;
  arm.film(Webcam::kLook[0], Webcam::kLook[1], Webcam::kFar, 180 + side / kDeg, -up / kDeg);  // see what it sees
  Spot hand{}, goal{};
  int unseen = 1000;  // decisions since the webcam last said something

  // Places it can reach.
  Ik ik(arm.model);
  const auto pretend_goal = [&] {
    std::normal_distribution<> away(0, 0.5);
    while (true) {
      Joints q = kHome;
      for (int j = 0; j < 6; j++) q[j] = arm.broken[j] ? arm.data->qpos[j] : std::clamp(q[j] + away(random), kLowest[j], kHighest[j]);
      const auto place = ik.forward(q).position;
      if (place[2] < 0.06 || place[0] < 0.05) continue;
      if (!arm.real()) arm.marks = {{place, place, 0.007, {0.9f, 0.2f, 0.2f, 1}}};
      return webcam.see(place.data());
    }
  };

  arm.move(kHome, 1);
  for (int joint : breaks) arm.broken[joint] = true;
  Joints command = arm.q;
  std::vector<float> action(6, 0);
  std::array<bool, 7> held{};
  for (int step = 0; step <= goals * kGoal; step++) {
    unseen++;
    if (!arm.real()) {
      unseen = 0;
      hand = webcam.see(arm.site("tip"));
      if (step && step % kGoal == 0) std::printf("%.0f mm off\n", 1000 * webcam.metres(hand, goal, arm.site("tip")));
      if (step % kGoal == 0) goal = pretend_goal();
    }
    for (std::istringstream line; messages.next(line);) {
      std::string what;
      Spot h, g;
      if (line >> what >> h[0] >> h[1] >> g[0] >> g[1] && what == "touch") hand = h, goal = g, unseen = 0;
    }
    if (unseen < 5) {
      std::vector<float> x = {float(hand[0]), float(hand[1]),           float(goal[0]),
                              float(goal[1]), float(goal[0] - hand[0]), float(goal[1] - hand[1])};
      for (int j = 0; j < 6; j++) x.push_back(command[j] - kHome[j]);
      x.insert(x.end(), action.begin(), action.end());
      x.push_back(std::min(step, kAttempt) / float(kAttempt));
      action = policy(x);
    } else {
      std::fill(action.begin(), action.end(), 0);  // it can't see, so it stops
    }
    const Joints before = command;
    for (int j = 0; j < 6; j++) command[j] = std::clamp(command[j] + kSpeed * action[j], kLowest[j], kHighest[j]);
    for (int k = 1; k <= kTicks; k++) {
      Joints now = command;
      for (int j = 0; j < 6; j++) now[j] = before[j] + (command[j] - before[j]) * k / kTicks;
      arm.step(now);
    }
    if (arm.view)
      for (int j = 0; j < 6; j++) {
        const bool pressed = arm.view->pressed(GLFW_KEY_1 + j);
        if (pressed && !held[j]) arm.broken[j] = !arm.broken[j];
        held[j] = pressed;
      }
    arm.caption = "";
    for (int j = 0; j < 6; j++)
      if (arm.broken[j]) arm.caption += (arm.caption.empty() ? "dead: " : ", ") + std::string(kNames[j]);
  }
}
