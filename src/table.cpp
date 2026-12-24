#include "table.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include "picker.h"

namespace {
constexpr Joints kAside = degrees({88, 120, -100, 0, -40, 0, 40});

// Everything in the scene that isn't tied down.
std::vector<std::string> loose(const Arm& arm) {
  std::vector<std::string> names;
  for (int j = 0; j < arm.model->njnt; j++)
    if (arm.model->jnt_type[j] == mjJNT_FREE) names.push_back(mj_id2name(arm.model, mjOBJ_BODY, arm.model->jnt_bodyid[j]));
  return names;
}
}  // namespace

void scatter(Arm& arm) {
  std::mt19937 random(std::random_device{}());
  std::vector<std::array<double, 2>> taken;
  for (const std::string& name : loose(arm)) {
    std::array<double, 2> spot;
    do spot = Picker::spot(random, 0.65);
    while (std::any_of(taken.begin(), taken.end(), [&](const auto& t) { return std::hypot(t[0] - spot[0], t[1] - spot[1]) < 0.032; }));
    taken.push_back(spot);
    arm.place(name, spot[0], spot[1], spot[1] * 20);
  }
}

std::vector<Cube> look(Arm& arm, Messages& messages) {
  std::vector<Cube> cubes;
  arm.move(kAside, 1);
  arm.hold(0.6);
  if (!arm.watched()) {
    for (const std::string& name : loose(arm)) {
      const double *at = arm.body(name), *r = arm.data->xmat + 3 * (at - arm.data->xpos);
      cubes.push_back({name, at[0], at[1], std::atan2(r[3], r[0])});
    }
    return cubes;
  }

  // The first answer may still be about a moment ago, so it takes the second one.
  std::istringstream line;
  while (messages.next(line)) {
  }
  int heard = 0;
  for (const auto start = std::chrono::steady_clock::now();
       heard < 2 && std::chrono::steady_clock::now() - start < std::chrono::seconds(10);) {
    arm.hold(kTick);
    std::string word;
    if (messages.next(line) && line >> word && word == "cubes") heard++;
  }
  if (heard < 2)
    std::puts("I can't see. Is vision/cubes.py running?");
  else
    for (Cube cube; line >> cube.colour >> cube.x >> cube.y >> cube.yaw;) cubes.push_back(cube);
  return cubes;
}
