// The arm moves like a person in a mood:  alive happy
// Without a mood it goes through all of them. Left and right arrows change it.
// With vision/look.py running, it looks at your face.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "arm.h"
#include "ik.h"
#include "messages.h"
#include "mood.h"

constexpr std::array<double, 3> kHead = {0.08, 0, 0.165};  // where the hand rests, as if it were a head
constexpr double kNod = 0.25;                              // looking down a little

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
  return hand;
}

std::vector<Mark> eyes(const Arm& arm) {
  std::vector<Mark> marks;
  const double *at = arm.site("camera"), *r = arm.data->site_xmat + 3 * (arm.site("camera") - arm.data->site_xpos);
  for (double side : {-0.011, 0.011}) {
    const auto spot = [&](double x, double y, double z) {
      std::array<double, 3> p;
      for (int i = 0; i < 3; i++) p[i] = at[i] + r[3 * i] * x + r[3 * i + 1] * y + r[3 * i + 2] * z;
      return p;
    };
    const auto ball = spot(0.004, side, 0.02), pupil = spot(0.0095, side, 0.0225);
    marks.push_back({ball, ball, 0.0095, {1, 1, 1, 1}});
    marks.push_back({pupil, pupil, 0.0048, {0.08f, 0.08f, 0.1f, 1}});
  }
  return marks;
}

int main(int argc, char** argv) {
  Arm arm(argc, argv, "table.xml");
  Ik ik(arm.model, "camera");
  Mood generator(POLICY_DIR "moods.net");
  Messages messages;
  int mood = 0;
  bool wander = arm.args.empty();
  if (!wander && (mood = Mood::find(arm.args[0])) < 0) {
    std::puts("The moods are:");
    for (const std::string& name : Mood::names()) std::printf("  %s\n", name.c_str());
    return 1;
  }
  const double seconds = arm.args.size() > 1 ? std::stod(arm.args[1]) : 1e9;

  const int moods = int(Mood::names().size());
  double yaw = 0, pitch = 0, look_yaw = 0, look_pitch = 0;
  int unseen = 0;
  bool held = false;
  Joints q = degrees({0, 105, -80, 0, -30, 0, 10});
  for (int i = 0; i < 50; i++) ik.follow(pose({}, 0, 0), q);
  arm.move(q, 1);
  for (long tick = 1; tick * kTick < seconds; tick++) {
    if (wander && tick % 350 == 0) mood = (mood + 1) % moods;
    if (arm.view) {
      const int change = arm.view->pressed(GLFW_KEY_RIGHT) - arm.view->pressed(GLFW_KEY_LEFT);
      if (change && !held) mood = (mood + change + moods) % moods, wander = false;
      held = change;
    }
    unseen++;
    for (std::istringstream line; messages.next(line);) {
      std::string what, name;
      line >> what;
      if (what == "look" && line >> look_yaw >> look_pitch) unseen = 0;
      if (what == "mood" && line >> name && Mood::find(name) >= 0) mood = Mood::find(name), wander = false;
    }
    if (unseen > 100) look_yaw = look_pitch = 0;
    yaw += 0.08 * (std::clamp(look_yaw, -1.2, 1.2) - yaw);
    pitch += 0.08 * (std::clamp(look_pitch, -0.5, 0.5) - pitch);

    const Mood::Motion motion = generator.next(mood);
    ik.follow(pose(motion, yaw, pitch), q, 0.04);
    q[6] = std::clamp(motion[6], 0.0, 0.7);
    arm.caption = Mood::names()[mood];
    arm.marks = eyes(arm);
    arm.step(q);
  }
}
