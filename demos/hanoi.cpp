// Solves the Towers of Hanoi with three blocks.
#include <cmath>
#include <cstdio>
#include "hand.h"

constexpr double kReach = 0.112, kSpread = 34 * kDeg;  // where the towers stand
constexpr double kBlock = 0.012;                       // block height
constexpr double kOpen = 40 * kDeg, kClosed = 6 * kDeg;
constexpr double kAbove = 0.055;
constexpr double kAside = -0.003;  // keeps the fixed finger off the block

class Player {
 public:
  explicit Player(Arm& arm) : hand_(arm) {}

  void move_block(int from, int to) {
    std::printf("tower %d -> tower %d\n", from + 1, to + 1);
    const double source = --height_[from] * kBlock, target = height_[to]++ * kBlock;
    hand_.swing(over(from, kAbove, kAside), 0.9);
    hand_.slide(over(from, source, kAside), 0.7);
    hand_.slide(over(from, source), 0.2);
    hand_.grip(kClosed, 0.5);
    hand_.slide(over(from, kAbove), 0.7);
    hand_.swing(over(to, kAbove), 0.9);
    hand_.slide(over(to, target), 0.8);
    hand_.grip(kOpen, 0.4);
    hand_.slide(over(to, target, kAside), 0.2);
    hand_.slide(over(to, kAbove, kAside), 0.6);
  }

  void solve(int blocks, int from, int to) {
    if (!blocks) return;
    const int spare = 3 - from - to;
    solve(blocks - 1, from, spare);
    move_block(from, to);
    solve(blocks - 1, spare, to);
  }

 private:
  static Pose over(int tower, double z, double side = 0) {
    const double yaw = (1 - tower) * kSpread, c = std::cos(yaw), s = std::sin(yaw);
    return above_table(kReach * c - side * s, kReach * s + side * c, z + 0.005, yaw);
  }

  Hand hand_;
  int height_[3] = {3, 0, 0};
};

int main(int argc, char** argv) {
  Arm arm(argc, argv, "hanoi.xml");
  Hand(arm).grip(kOpen, 0.3);
  Player(arm).solve(3, 0, 2);
  arm.move(kHome, 1.5);
  arm.hold(1);
}
