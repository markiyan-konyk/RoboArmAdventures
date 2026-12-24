// Shows the webcam the arm in thirty poses. vision/measure.py works out how crooked the horns are,
// and the Nano remembers it.
#include <cstdio>
#include <random>
#include "hand.h"
#include "messages.h"

constexpr int kPoses = 30;

int main(int argc, char** argv) {
  Arm arm(argc, argv, "cubes.xml");
  Hand hand(arm);
  Ik ik(arm.model);
  Messages messages;
  hand.grip(Hand::kOpen, 0.5);
  hand.swing(above_table(0.115, 0, 0.003), 1.5);
  arm.place("green", arm.site("tip")[0], arm.site("tip")[1] + 0.0015);
  arm.place("orange", 0.09, 0.1);
  arm.wait("Start vision/measure.py, and put a green cube between the fingers.");
  hand.grip(0, 0.5);
  hand.slide(above_table(0.1, 0, 0.05), 0.5);

  std::mt19937 random(1);
  const auto between = [&](double low, double high) { return std::uniform_real_distribution<>(low, high)(random) * kDeg; };
  for (int i = 0; i < kPoses;) {
    const Joints q = {between(-60, 60), between(50, 120), between(-100, -20), between(-60, 60), between(-90, 30), between(-80, 80), 0};
    const Pose pose = ik.forward(q);
    if (pose.position[2] < 0.05 || pose.position[0] < 0.07) continue;
    arm.move(q, 1.5);
    arm.hold(0.5);
    std::string line = "pose";
    for (int j = 0; j < 6; j++) line += " " + std::to_string(q[j]);
    messages.tell(line);
    arm.hold(0.3);
    arm.caption = std::to_string(++i) + " of " + std::to_string(kPoses);
  }
  messages.tell("done");
  arm.move(kHome, 1.5);

  std::istringstream line;
  std::string word;
  for (int tick = 0; tick < 3000; tick++) {
    arm.hold(kTick);
    if (!messages.next(line) || !(line >> word) || word != "crooked") continue;
    for (int joint = 1; joint < 5; joint++) {
      double angle;
      line >> angle;
      if (arm.real()) arm.nano().correct(joint, angle);
    }
    std::puts(arm.real() ? "Corrected." : "The real arm would be corrected now.");
    return 0;
  }
  std::puts("No answer.");
}
