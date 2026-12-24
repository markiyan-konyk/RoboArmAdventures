// Sorts coloured cubes: warm colours to the left, cold ones to the right.
// vision/cubes.py says where they are. Without it, the simulation tells.
#include <cmath>
#include <cstdio>
#include <map>
#include "hand.h"
#include "picker.h"
#include "table.h"

constexpr double kReach = 0.118;
const std::map<std::string, double> kPlaces = {{"red", 88}, {"orange", 74}, {"yellow", 60}, {"green", -60}, {"blue", -74}, {"purple", -88}};

int main(int argc, char** argv) {
  Arm arm(argc, argv, "cubes.xml");
  Hand hand(arm);
  Picker picker(arm);
  Messages messages;
  scatter(arm);
  for (int attempt = 0; attempt < 20; attempt++) {
    const Cube* next = nullptr;
    const std::vector<Cube> cubes = look(arm, messages);
    for (const Cube& cube : cubes) {
      const double yaw = kPlaces.at(cube.colour) * kDeg;
      const bool home = std::hypot(cube.x - kReach * std::cos(yaw), cube.y - kReach * std::sin(yaw)) < 0.015;
      if (!home && cube.x > 0 && (!next || std::abs(cube.y) < std::abs(next->y))) next = &cube;
    }
    if (!next) break;
    std::printf("%s: %.0f %.0f mm\n", next->colour.c_str(), 1000 * next->x, 1000 * next->y);
    arm.caption = next->colour;
    picker.pick(next->x, next->y, next->yaw);
    const double yaw = kPlaces.at(next->colour) * kDeg;
    hand.put(kReach * std::cos(yaw), kReach * std::sin(yaw), 0.009, yaw);
  }
  arm.caption = "";
  arm.move(kHome, 1.5);
  arm.hold(1);
}
