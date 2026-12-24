// Solves the Towers of Hanoi with three blocks.
#include <cmath>
#include <cstdio>
#include "hand.h"

constexpr double kReach = 0.112, kSpread = 34 * kDeg;  // where the towers stand
constexpr double kBlock = 0.012;                       // block height
constexpr double kGrip = 0.005;                        // how high above its bottom a block is held

int height[3] = {3, 0, 0};

void move_block(Hand& hand, int from, int to) {
  std::printf("tower %d -> tower %d\n", from + 1, to + 1);
  const double source = (1 - from) * kSpread, target = (1 - to) * kSpread;
  hand.take(kReach * std::cos(source), kReach * std::sin(source), --height[from] * kBlock + kGrip, source);
  hand.put(kReach * std::cos(target), kReach * std::sin(target), height[to]++ * kBlock + kGrip, target);
}

void solve(Hand& hand, int blocks, int from, int to) {
  if (!blocks) return;
  const int spare = 3 - from - to;
  solve(hand, blocks - 1, from, spare);
  move_block(hand, from, to);
  solve(hand, blocks - 1, spare, to);
}

// The arm stacks the real blocks itself, so they stand exactly where it expects them.
void load(Arm& arm, Hand& hand) {
  height[0] = 0;
  for (const std::string block : {"longest", "middle", "shortest"}) {
    hand.grip(Hand::kOpen, 0.3);
    hand.swing(above_table(kReach, 0, kGrip), 1.5);
    arm.wait("Put the " + block + " block between the fingers, pointing at the base.");
    hand.grip(Hand::kClosed, 0.5);
    hand.put(kReach * std::cos(kSpread), kReach * std::sin(kSpread), height[0]++ * kBlock + kGrip, kSpread);
  }
}

int main(int argc, char** argv) {
  Arm arm(argc, argv, "hanoi.xml");
  Hand hand(arm);
  if (arm.real()) load(arm, hand);
  solve(hand, 3, 0, 2);
  arm.move(kHome, 1.5);
  arm.hold(1);
}
