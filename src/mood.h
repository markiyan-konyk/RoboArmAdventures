#pragma once
#include <array>
#include <random>
#include <string>
#include <vector>
#include "network.h"

// Makes up motion in a mood, on and on. The network learned it from people: see docs/moods.md.
class Mood {
 public:
  // Where the hand goes: forward, left, up in metres, a rotation as axis times angle, the opening of the gripper.
  using Motion = std::array<double, 7>;

  explicit Mood(const std::string& file, unsigned seed = 1);

  Motion next(int mood);  // the next 20 ms

  static const std::vector<std::string>& names();
  static int find(const std::string& name);  // -1 if there's no such mood

 private:
  using Frame = std::array<float, 7>;

  void think(int mood);

  Network network_;
  std::mt19937 random_;
  std::vector<Frame> frames_;  // decided so far
  std::vector<float> draft_;   // the piece it's working on
  int step_ = 0;
  int tick_ = 0;
};
