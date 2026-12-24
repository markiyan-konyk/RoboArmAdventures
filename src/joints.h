#pragma once
#include <array>

// Radians, in this order: base, shoulder, elbow, forearm, wrist, tool, gripper.
using Joints = std::array<double, 7>;

constexpr double kDeg = 3.14159265358979 / 180;
constexpr double kTick = 0.02;           // seconds between commands
constexpr double kFastest = 6 * kDeg;    // what the Nano allows in one tick

constexpr Joints degrees(Joints q) {
  for (double& angle : q) angle *= kDeg;
  return q;
}

inline constexpr const char* kNames[7] = {"base", "shoulder", "elbow", "forearm", "wrist", "tool", "gripper"};
inline constexpr Joints kLowest = degrees({-90, 5, -105, -90, -105, -90, 0});
inline constexpr Joints kHighest = degrees({90, 175, 0, 90, 65, 90, 50});
inline constexpr Joints kHome = degrees({0, 98, -88, 0, -35, 0, 20});
