#include "nano.h"

#include <cmath>
#include <filesystem>
#include <sstream>
#include <fcntl.h>
#include <poll.h>
#include <termios.h>
#include <unistd.h>
#include "fail.h"

namespace {
// The same as in firmware/arm/arm.ino.
constexpr int kServoJoint[9] = {0, 1, 1, 2, 2, 3, 4, 5, 6};
constexpr double kReferenceStep[7] = {45, -45, 45, 45, -45, 45, 45};  // degrees between the two reference angles

std::string find_port() {
  for (const char* name : {"/dev/ttyUSB0", "/dev/ttyUSB1", "/dev/ttyACM0", "/dev/ttyACM1"})
    if (std::filesystem::exists(name)) return name;
  fail("No Arduino found. Is the USB cable plugged in?");
}
}  // namespace

Nano::Nano(std::string port) {
  if (port.empty()) port = find_port();
  fd_ = open(port.c_str(), O_RDWR | O_NOCTTY);
  if (fd_ < 0) fail("Can't open " + port + ". See tutorials/1_connect.md.");
  termios tty{};
  cfmakeraw(&tty);
  tty.c_cflag |= CLOCAL | CREAD;
  cfsetspeed(&tty, B115200);
  tcsetattr(fd_, TCSANOW, &tty);

  // Opening the port restarts the Nano, which then says hello.
  std::string hello = read_line(3);
  if (hello.rfind("arm", 0) != 0) hello = ask("?");
  if (hello.rfind("arm no-pca", 0) == 0) fail("The Nano can't find the PCA9685. Check its four wires.");
  if (hello.rfind("arm ready", 0) != 0) fail("The Nano isn't running firmware/arm.");
}

Nano::~Nano() {
  if (fd_ >= 0) close(fd_);
}

void Nano::write_line(const std::string& line) {
  const std::string text = line + "\n";
  if (write(fd_, text.data(), text.size()) < 0) fail("Lost the Arduino.");
}

std::string Nano::read_line(double timeout) {
  while (true) {
    if (const size_t end = buffer_.find('\n'); end != std::string::npos) {
      std::string line = buffer_.substr(0, end);
      buffer_.erase(0, end + 1);
      if (!line.empty() && line.back() == '\r') line.pop_back();
      return line;
    }
    pollfd ready{fd_, POLLIN, 0};
    if (poll(&ready, 1, int(timeout * 1000)) <= 0) return "";
    char chunk[128];
    const ssize_t n = read(fd_, chunk, sizeof chunk);
    if (n <= 0) fail("Lost the Arduino.");
    buffer_.append(chunk, n);
  }
}

std::string Nano::ask(const std::string& command) {
  write_line(command);
  return read_line(3);
}

void Nano::send(const Joints& q) {
  std::string line = "q";
  for (double angle : q) line += " " + std::to_string(std::lround(angle / kDeg * 10));
  write_line(line);
}

void Nano::correct(int joint, double angle) {
  std::istringstream answer(ask("?"));
  std::string word;
  for (int i = 0; i < 9; i++) answer >> word;
  for (int servo = 0; servo < 9; servo++) {
    int first, second;
    answer >> first >> second;
    if (kServoJoint[servo] != joint) continue;
    const double turn = angle / kDeg * (second - first) / kReferenceStep[joint];
    ask("c " + std::to_string(servo) + " " + std::to_string(std::lround(first - turn)) + " " + std::to_string(std::lround(second - turn)));
  }
  ask("s");
}

Joints Nano::pose() {
  std::istringstream answer(ask("?"));
  std::string arm, state;
  answer >> arm >> state;
  Joints q;
  for (double& angle : q) {
    answer >> angle;
    angle *= kDeg / 10;
  }
  return q;
}
