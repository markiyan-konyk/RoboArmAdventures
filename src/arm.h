#pragma once
#include <chrono>
#include <memory>
#include <string>
#include <vector>
#include "joints.h"
#include "nano.h"
#include "view.h"

// Every program moves the simulated arm. With --real, the same commands also go to the real one.
//
//   --real [port]    drive the real arm too
//   --video file     record a video instead of opening a window
//   --headless       no window
//   --webcam         draw what a webcam would see, for the programs in vision/
//   --crooked        pretend that every horn is up to 2.5 degrees off
class Arm {
 public:
  Arm(int argc, char** argv, const std::string& scene = "cubes.xml");
  ~Arm();
  Arm(const Arm&) = delete;
  Arm& operator=(const Arm&) = delete;

  void step(const Joints& goal);  // one command, 20 ms
  void move(const Joints& goal, double seconds);
  void hold(double seconds) { move(q, seconds); }
  void wait(const std::string& message);  // for Enter. Skipped without --real

  void film(double x, double z, double distance, double angle, double tilt = -22);  // where the window looks from

  bool real() const { return nano_ != nullptr; }
  bool watched() const { return real() || webcam_; }  // by a webcam, or a pretend one
  Nano& nano() { return *nano_; }
  const double* site(const std::string& name) const;
  const double* body(const std::string& name) const;
  void place(const std::string& body, double x, double y, double yaw = 0);  // puts a simulated thing on the table

  Joints q = kHome;              // the last command
  std::array<bool, 7> broken{};  // joints that ignore commands from now on
  mjModel* model;
  mjData* data;
  std::unique_ptr<View> view;
  std::vector<Mark> marks;
  std::string caption;
  std::vector<std::string> args;  // what's left of the command line

 private:
  void park();

  std::unique_ptr<Nano> nano_;
  Joints sent_{}, crooked_{};
  std::chrono::steady_clock::time_point next_;
  bool paced_ = true;
  bool webcam_ = false;
  bool parking_ = false;
};
