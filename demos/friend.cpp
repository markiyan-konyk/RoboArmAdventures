// The arm is alive, and does what vision/ask.py and vision/game.py ask it to:
//   mood happy    look 0.2 0.1    do nod    do shake    do give red    do put red left    do play rock
// It answers "done" or "sorry" with a reason.
#include <cmath>
#include <cstdio>
#include <map>
#include "creature.h"
#include "hand.h"
#include "picker.h"
#include "table.h"

class Friend {
 public:
  explicit Friend(Arm& arm) : arm_(arm), creature_(arm), hand_(arm), picker_(arm) { creature_.wake(); }

  void live() {
    for (std::istringstream line; messages_.next(line);) {
      std::string what, name;
      double yaw, pitch;
      line >> what;
      if (what == "look" && line >> yaw >> pitch) creature_.look(yaw, pitch);
      if (what == "mood" && line >> name && Mood::find(name) >= 0) mood_ = Mood::find(name);
      if (what == "do") messages_.tell(obey(line));
    }
    arm_.caption = Mood::names()[mood_];
    creature_.live(mood_);
  }

 private:
  std::string obey(std::istringstream& line) {
    std::string what, colour, place;
    line >> what >> colour >> place;
    if (what == "nod" || what == "shake") {
      for (int k = 0; k < 6; k++)
        for (int i = 0; i < 14; i++) {
          const double swing = k == 5 ? 0 : k % 2 ? 0.45 : -0.45;
          what == "nod" ? creature_.look(0, swing) : creature_.look(1.3 * swing, 0);
          creature_.live(mood_);
        }
      return "done";
    }
    if (what == "play") {
      const std::map<std::string, double> signs = {{"rock", 0}, {"scissors", 20}, {"paper", 50}};
      const Joints up = degrees({0, 95, -60, 0, -35, 0, 0}), down = degrees({0, 85, -75, 0, -45, 0, 0});
      arm_.move(up, 0.5);
      for (int k = 0; k < 3; k++) {
        arm_.move(down, 0.25);
        arm_.move(up, 0.25);
      }
      Joints show = down;
      show[6] = signs.at(colour) * kDeg;
      arm_.move(show, 0.2);
      arm_.hold(1.5);
      creature_.wake();
      return "done";
    }
    if (what != "give" && what != "put") return "sorry I don't know how to " + what;

    arm_.marks.clear();
    arm_.caption = what + " " + colour + " " + place;
    const std::vector<Cube> cubes = look(arm_, messages_);
    const auto cube = std::find_if(cubes.begin(), cubes.end(), [&](const Cube& c) { return c.colour == colour; });
    std::string answer = "done";
    if (cube == cubes.end()) {
      answer = "sorry I can't see anything " + colour;
    } else {
      picker_.pick(cube->x, cube->y, cube->yaw);
      if (what == "give") {
        hand_.swing({{0.16, 0, 0.13}, {1, 0, 0, 0, 1, 0, 0, 0, 1}}, 1.5);
        arm_.hold(1.5);
        hand_.grip(Hand::kOpen, 0.5);
        arm_.hold(0.5);
      } else {
        const double yaw = (place == "left" ? 70 : place == "right" ? -70 : 0) * kDeg;
        hand_.put(0.118 * std::cos(yaw), 0.118 * std::sin(yaw), 0.009, yaw);
      }
    }
    creature_.wake();
    return answer;
  }

  Arm& arm_;
  Creature creature_;
  Hand hand_;
  Picker picker_;
  Messages messages_;
  int mood_ = 0;
};

int main(int argc, char** argv) {
  Arm arm(argc, argv, "cubes.xml");
  scatter(arm);
  Friend buddy(arm);
  while (true) buddy.live();
}
