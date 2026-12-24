// Sorts coloured cubes: warm colours to the left, cold ones to the right.
// vision/cubes.py says where they are. Without it, the simulation tells.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <map>
#include "hand.h"
#include "messages.h"
#include "picker.h"

struct Cube {
  std::string colour;
  double x, y, yaw;
};

constexpr Joints kAway = degrees({88, 120, -100, 0, -40, 0, 40});
constexpr double kReach = 0.118;
const std::vector<const char*> kSimulated = {"orange", "yellow", "green", "blue"};
const std::map<std::string, double> kPlaces = {{"red", 88}, {"orange", 74}, {"yellow", 60}, {"green", -60}, {"blue", -74}, {"purple", -88}};

// Steps aside and looks at the table.
std::vector<Cube> look(Arm& arm, Messages& messages) {
  std::vector<Cube> cubes;
  std::istringstream line;
  arm.move(kAway, 1);
  arm.hold(0.6);
  while (messages.next(line)) {}
  bool seen = false;
  for (int i = 0; i < 50 && !seen; i++) {
    arm.hold(kTick);
    seen = messages.next(line);
  }
  if (seen) {
    std::string word;
    line >> word;
    for (Cube cube; line >> cube.colour >> cube.x >> cube.y >> cube.yaw;) cubes.push_back(cube);
  } else if (!arm.real()) {
    for (const char* name : kSimulated) {
      const double *at = arm.body(name), *r = arm.data->xmat + 3 * (at - arm.data->xpos);
      cubes.push_back({name, at[0], at[1], std::atan2(r[3], r[0])});
    }
  } else {
    std::puts("I can't see. Is vision/cubes.py running?");
  }
  return cubes;
}

int main(int argc, char** argv) {
  Arm arm(argc, argv, "cubes.xml");
  Hand hand(arm);
  Picker picker(arm);
  Messages messages;

  std::mt19937 random(std::random_device{}());
  std::vector<std::array<double, 2>> taken;
  for (const char* name : kSimulated) {
    std::array<double, 2> spot;
    do spot = Picker::spot(random, 0.65);
    while (std::any_of(taken.begin(), taken.end(), [&](const auto& t) { return std::hypot(t[0] - spot[0], t[1] - spot[1]) < 0.032; }));
    taken.push_back(spot);
    arm.place(name, spot[0], spot[1], spot[1] * 20);
  }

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
