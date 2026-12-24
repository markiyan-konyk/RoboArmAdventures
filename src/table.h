#pragma once
#include <string>
#include <vector>
#include "arm.h"
#include "messages.h"

struct Cube {
  std::string colour;
  double x, y, yaw;
};

// The coloured cubes of robot/cubes.xml, or the real ones when vision/cubes.py is running.
void scatter(Arm& arm);                                   // throws the simulated ones on the table
std::vector<Cube> look(Arm& arm, Messages& messages);     // steps aside and looks at the table
