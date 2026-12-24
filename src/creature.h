#pragma once
#include "arm.h"
#include "ik.h"
#include "mood.h"

// The arm as a living thing. Its hand is a head that moves in a mood and looks at you.
class Creature {
 public:
  explicit Creature(Arm& arm);

  void wake();                          // goes to where it lives
  void live(int mood);                  // the next 20 ms
  void look(double yaw, double pitch);  // where something is, seen from the head. It forgets after two seconds

 private:
  Arm& arm_;
  Ik ik_;
  Mood mood_;
  Joints q_;
  double yaw_ = 0, pitch_ = 0, look_yaw_ = 0, look_pitch_ = 0;
  int unseen_ = 1000;
};
