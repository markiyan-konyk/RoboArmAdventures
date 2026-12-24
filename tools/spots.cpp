// Shows the webcam where things are: the arm puts a cube on nine spots, and vision/cubes.py --learn watches.
#include <cmath>
#include <cstdio>
#include "hand.h"
#include "messages.h"

constexpr double kGrip = 0.004;
constexpr double kMiddle = 0.0015;  // a 15 mm cube isn't quite in the middle of the hand
constexpr Joints kAway = degrees({88, 120, -100, 0, -40, 0, 0});

int main(int argc, char** argv) {
  Arm arm(argc, argv, "pick.xml");
  Hand hand(arm);
  Messages messages;
  const auto show = [&](const std::string& what) {
    Joints away = kAway;
    away[6] = arm.q[6];
    arm.move(away, 1);
    arm.hold(0.5);
    messages.tell(what);
    arm.hold(0.7);
  };

  double x = 0.115, y = 0, yaw = 0;
  hand.grip(Hand::kOpen, 0.5);
  hand.swing(above_table(x, y, kGrip), 1.5);
  arm.place("block", x, y + kMiddle);
  arm.wait("Start vision/cubes.py --learn, and put a cube between the fingers.");
  hand.grip(Hand::kClosed, 0.5);
  show("empty");
  for (const auto& [reach, turn] :
       {std::pair{0.105, 50}, {0.13, 50}, {0.125, 32}, {0.1, 0}, {0.13, 5}, {0.115, -8}, {0.125, -32}, {0.105, -50}, {0.13, -50}}) {
    yaw = turn * kDeg;
    x = reach * std::cos(yaw);
    y = reach * std::sin(yaw);
    hand.put(x, y, kGrip, yaw);
    char spot[60];
    std::snprintf(spot, sizeof spot, "spot %.4f %.4f", x - kMiddle * std::sin(yaw), y + kMiddle * std::cos(yaw));
    show(spot);
    hand.take(x, y, kGrip, yaw);
  }
  hand.put(x, y, kGrip, yaw);
  arm.move(kHome, 1.5);
  messages.tell("done");
}
