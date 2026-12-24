// Throws a cube into a mug, straight ahead. Say how far the mug is from the middle of the base, in mm:  toss 280
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include "fail.h"
#include "hand.h"

// The learned throw for a distance, in between the ones in the file: see learning/toss.py.
std::array<double, 10> recall(double distance) {
  std::ifstream file(POLICY_DIR "toss.txt");
  std::array<double, 11> nearer, further;
  const auto read = [&](std::array<double, 11>& row) {
    for (double& number : row) file >> number;
    return bool(file);
  };
  read(nearer);
  if (distance < nearer[0]) fail("Too close.");
  while (read(further) && further[0] < distance) nearer = further;
  if (!file) fail("Too far.");
  const double t = (distance - nearer[0]) / (further[0] - nearer[0]);
  std::array<double, 10> throw_;
  for (size_t i = 0; i < 10; i++) throw_[i] = nearer[i + 1] + t * (further[i + 1] - nearer[i + 1]);
  return throw_;
}

int main(int argc, char** argv) {
  Arm arm(argc, argv, "toss.xml");
  Hand hand(arm);
  const double distance = (arm.args.empty() ? 280 : std::stod(arm.args[0])) / 1000;
  const int times = arm.args.size() < 2 ? 1 : std::stoi(arm.args[1]);
  const std::array<double, 10> swing = recall(distance);
  arm.data->mocap_pos[0] = distance;
  arm.film(0.14, 0.1, 0.62, 118);

  int in = 0;
  for (int i = 0; i < times; i++) {
    hand.grip(Hand::kOpen, 0.3);
    hand.swing(above_table(0.115, 0, 0.0015), 1.2);
    arm.place("block", 0.115, 0.0015);
    arm.wait("Put a cube between the fingers.");
    hand.grip(6 * kDeg, 0.4);
    hand.slide(above_table(0.1, 0, 0.05), 0.6);

    Joints start = kHome;
    for (int k = 0; k < 3; k++) start[std::array{1, 2, 4}[k]] = swing[k] * kDeg;
    start[6] = 6 * kDeg;
    arm.move(start, 1.5);
    arm.hold(0.5);
    for (int tick = 0; tick < 50; tick++) {
      const double time = tick * kTick;
      Joints goal = start;
      for (int k = 0; k < 3; k++) {
        const double late = k ? swing[6 + k] : 0, part = std::clamp((time - late) / swing[6], 0.0, 1.0);
        goal[std::array{1, 2, 4}[k]] += (swing[3 + k] - swing[k]) * kDeg * part;
      }
      if (time > swing[9]) goal[6] = 48 * kDeg;
      arm.step(goal);
    }
    const double* cube = arm.body("block");
    in += std::hypot(cube[0] - distance, cube[1]) < 0.035 && cube[2] < 0.06;
    arm.caption = std::to_string(in) + " of " + std::to_string(i + 1);
    arm.move(kHome, 1.5);
  }
  if (!arm.real()) std::printf("%d of %d in the mug.\n", in, times);
}
