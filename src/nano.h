#pragma once
#include <string>
#include "joints.h"

// USB link to the Arduino. The protocol is in docs/firmware.md.
class Nano {
 public:
  explicit Nano(std::string port = "");  // finds the port by itself if empty
  ~Nano();
  Nano(const Nano&) = delete;
  Nano& operator=(const Nano&) = delete;

  void send(const Joints& q);
  std::string ask(const std::string& command);  // sends a line, returns the answer

  void on() { ask("1"); }
  void off() { ask("0"); }
  Joints pose();                          // the last commanded pose, also after a restart
  void correct(int joint, double angle);  // changes the calibration: this joint really is `angle` further than it says

 private:
  void write_line(const std::string& line);
  std::string read_line(double timeout);

  int fd_ = -1;
  std::string buffer_;
};
