// The learned policy picks up a cube, in simulation:  pick 20
// With the real arm, say where the cube is (mm from the middle of the base, forward and left, and degrees):  pick 110 0 0 --real
#include <cmath>
#include <cstdio>
#include <random>
#include "picker.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv, "pick.xml");
  Picker picker(arm);
  if (arm.args.size() == 3) {
    const double x = std::stod(arm.args[0]) / 1000, y = std::stod(arm.args[1]) / 1000, yaw = std::stod(arm.args[2]) * kDeg;
    arm.place("block", x, y, yaw);
    arm.wait("Put the cube there.");
    picker.pick(x, y, yaw);
    arm.wait("Hold your hand under it.");
    arm.move(Picker::kReady, 1.5);
    return 0;
  }

  const int attempts = arm.args.empty() ? 10 : std::stoi(arm.args[0]);
  std::mt19937 random(std::random_device{}());
  int picked = 0;
  for (int i = 1; i <= attempts; i++) {
    const auto [x, y] = Picker::spot(random);
    const double yaw = std::uniform_real_distribution<>(-0.8, 0.8)(random);
    arm.move(Picker::kReady, 0.5);
    arm.place("block", x, y, yaw);
    picker.pick(x, y, yaw);
    picked += arm.body("block")[2] > 0.03;
    arm.caption = std::to_string(picked) + " of " + std::to_string(i);
  }
  std::printf("Picked up %d of %d.\n", picked, attempts);
}
