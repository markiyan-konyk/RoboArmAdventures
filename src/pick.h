#pragma once
#include "robot.h"

// Moves the block from x = 100 mm to 62 degrees right of the arm.
inline void pick(Robot& arm) {
  auto go = [&](double base, double shoulder, double elbow, double wrist, double grip, double s) {
    const double r = 3.14159265358979 / 180;
    arm.move({base * r, shoulder * r, elbow * r, 0, wrist * r, 0, grip * r}, s);
  };
  go(0, 57.6, -53.7, -94.0, 42, 1.4);
  go(0, 51.8, -78.4, -63.4, 42, 1.2);
  go(0, 51.8, -78.4, -63.4, 0, 0.8);
  go(0, 57.6, -53.7, -94.0, 0, 1.2);
  go(-62, 47.9, -42.3, -95.6, 0, 1.6);
  go(-62, 44.6, -64.0, -70.6, 0, 1.2);
  go(-62, 44.6, -64.0, -70.6, 42, 0.6);
  go(-62, 47.9, -42.3, -95.6, 42, 1.0);
  go(0, 98, -88, -35, 20, 1.6);
}
