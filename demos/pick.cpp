// The learned grasp. The arm picks up a cube, puts it down somewhere else, looks if that worked, and again:  pick 20
// Or say where the cube is, in mm forward and left of the middle of the base, and in degrees:  pick 110 0 0
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "hand.h"
#include "picker.h"
#include "table.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv, "pick.xml");
  Hand hand(arm);
  Picker picker(arm);
  Messages messages;
  if (arm.args.size() == 3) {
    const double x = std::stod(arm.args[0]) / 1000, y = std::stod(arm.args[1]) / 1000, yaw = std::stod(arm.args[2]) * kDeg;
    arm.place("block", x, y, yaw);
    arm.wait("Put the cube there.");
    picker.pick(x, y, yaw);
    arm.hold(1);
    hand.put(x, y, 0.009, std::atan2(y, x));
    return 0;
  }

  const int attempts = arm.args.empty() ? 10 : std::stoi(arm.args[0]);
  std::mt19937 random(std::random_device{}());
  scatter(arm);
  int picked = 0;
  std::vector<Cube> cubes = look(arm, messages);
  for (int i = 1; i <= attempts && !cubes.empty(); i++) {
    picker.pick(cubes[0].x, cubes[0].y, cubes[0].yaw);
    const auto [x, y] = Picker::spot(random, 0.7);
    hand.put(x, y, 0.009, std::atan2(y, x));
    cubes = look(arm, messages);
    picked += std::any_of(cubes.begin(), cubes.end(), [x = x, y = y](const Cube& c) { return std::hypot(c.x - x, c.y - y) < 0.02; });
    arm.caption = std::to_string(picked) + " of " + std::to_string(i);
    std::puts(arm.caption.c_str());
  }
  if (cubes.empty()) std::puts("I can't see a cube.");
}
