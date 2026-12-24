#include "table.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include "picker.h"

namespace {
const std::vector<const char*> kSimulated = {"orange", "yellow", "green", "blue"};
constexpr Joints kAside = degrees({88, 120, -100, 0, -40, 0, 40});
}  // namespace

void scatter(Arm& arm) {
  std::mt19937 random(std::random_device{}());
  std::vector<std::array<double, 2>> taken;
  for (const char* name : kSimulated) {
    std::array<double, 2> spot;
    do spot = Picker::spot(random, 0.65);
    while (std::any_of(taken.begin(), taken.end(), [&](const auto& t) { return std::hypot(t[0] - spot[0], t[1] - spot[1]) < 0.032; }));
    taken.push_back(spot);
    arm.place(name, spot[0], spot[1], spot[1] * 20);
  }
}

std::vector<Cube> look(Arm& arm, Messages& messages) {
  std::vector<Cube> cubes;
  std::istringstream line;
  std::string word;
  arm.move(kAside, 1);
  arm.hold(0.6);
  while (messages.next(line)) {}
  for (int i = 0; i < 50; i++) {
    arm.hold(kTick);
    if (!messages.next(line) || !(line >> word) || word != "cubes") continue;
    for (Cube cube; line >> cube.colour >> cube.x >> cube.y >> cube.yaw;) cubes.push_back(cube);
    return cubes;
  }
  if (arm.real()) {
    std::puts("I can't see. Is vision/cubes.py running?");
    return cubes;
  }
  for (const char* name : kSimulated) {
    const double *at = arm.body(name), *r = arm.data->xmat + 3 * (at - arm.data->xpos);
    cubes.push_back({name, at[0], at[1], std::atan2(r[3], r[0])});
  }
  return cubes;
}
