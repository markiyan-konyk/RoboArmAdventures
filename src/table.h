#pragma once
#include <string>
#include <vector>
#include "arm.h"
#include "messages.h"

struct Cube {
  std::string colour;
  double x, y, yaw;
};

void scatter(Arm& arm);  // throws the simulated cubes on the table

// Steps aside and looks at the table. vision/cubes.py says what's there. Without it, the simulation does.
std::vector<Cube> look(Arm& arm, Messages& messages);
