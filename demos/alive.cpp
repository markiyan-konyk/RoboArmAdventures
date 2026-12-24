// The arm moves like a person in a mood:  alive happy
// Without a mood it goes through all of them. Left and right arrows change it.
// With vision/look.py running, it looks at your face.
#include <cstdio>
#include "creature.h"
#include "messages.h"

int main(int argc, char** argv) {
  Arm arm(argc, argv, "table.xml");
  int mood = arm.args.empty() ? 0 : Mood::find(arm.args[0]);
  bool wander = arm.args.empty();
  if (mood < 0) {
    std::puts("The moods are:");
    for (const std::string& name : Mood::names()) std::printf("  %s\n", name.c_str());
    return 1;
  }
  const double seconds = arm.args.size() > 1 ? std::stod(arm.args[1]) : 1e9;

  Creature creature(arm);
  Messages messages;
  const int moods = int(Mood::names().size());
  bool held = false;
  creature.wake();
  if (arm.view) arm.view->camera.lookat[2] = 0.1;
  for (int tick = 1; tick * kTick < seconds; tick++) {
    if (wander && tick % 350 == 0) mood = (mood + 1) % moods;
    if (arm.view) {
      const int change = arm.view->pressed(GLFW_KEY_RIGHT) - arm.view->pressed(GLFW_KEY_LEFT);
      if (change && !held) mood = (mood + change + moods) % moods, wander = false;
      held = change;
    }
    for (std::istringstream line; messages.next(line);) {
      std::string what, name;
      double yaw, pitch;
      line >> what;
      if (what == "look" && line >> yaw >> pitch) creature.look(yaw, pitch);
      if (what == "mood" && line >> name && Mood::find(name) >= 0) mood = Mood::find(name), wander = false;
    }
    arm.caption = Mood::names()[mood];
    creature.live(mood);
  }
}
