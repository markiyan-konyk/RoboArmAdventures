// Teaches the Nano which pulse puts each servo where. Do this once:  calibrate
// Then, for a more exact arm:  calibrate fine
#include <cmath>
#include <cstdio>
#include <sstream>
#include <string>
#include <vector>
#include <termios.h>
#include <unistd.h>
#include "fail.h"
#include "nano.h"

namespace {
struct Servo {
  const char* name;
  int joint;
  int partner;  // the servo on the other side of the same joint, already matched
};
const std::vector<Servo> servos = {
    {"base", 0, -1},    {"shoulder, left", 1, -1}, {"shoulder, right", 1, 1}, {"elbow, left", 2, -1}, {"elbow, right", 2, 3},
    {"forearm", 3, -1}, {"wrist", 4, -1},          {"tool", 5, -1},           {"gripper", 6, -1},
};
const char* poses[7][2] = {
    {"the arm points straight ahead, away from the drawer", "the arm points halfway between ahead and left (45 degrees)"},
    {"the upper arm stands straight up", "the upper arm leans forward by 45 degrees"},
    {"the forearm is level, at a right angle to the upper arm", "the forearm points up by 45 degrees"},
    {"the flat side of the forearm faces up", "the forearm is rolled by 45 degrees, its flat side towards the right"},
    {"the hand is in line with the forearm", "the hand is bent down by 45 degrees"},
    {"the gripper's flat deck is level", "the gripper is rolled by 45 degrees, the moving finger going up"},
    {"the fingers just touch", "the fingertips are 40 mm apart"},
};

// Reads single key presses.
class Keys {
 public:
  Keys() {
    tcgetattr(0, &before);
    std::atexit([] { tcsetattr(0, TCSANOW, &before); });
    termios raw = before;
    raw.c_lflag &= ~(ICANON | ECHO);
    tcsetattr(0, TCSANOW, &raw);
  }
  char next() {
    char c = 0;
    if (read(0, &c, 1) != 1) fail("No more keys.");
    return c;
  }

 private:
  static inline termios before;
};

class Calibrator {
 public:
  explicit Calibrator(const std::string& port) : nano_(port) {
    std::istringstream answer(nano_.ask("?"));
    std::string word;
    for (int i = 0; i < 9; i++) answer >> word;
    for (auto& pulse : pulses_) answer >> pulse[0] >> pulse[1];
  }
  ~Calibrator() { nano_.off(); }

  void rough() {
    std::puts("Hold the arm loosely the whole time. Each servo jumps when it switches on.\n");
    for (int i = 0; i < int(servos.size()); i++) {
      const Servo& servo = servos[i];
      std::printf("%d of 9: %s\nHold it so that %s.\nEnter switches the servo on.\n", i + 1, servo.name, poses[servo.joint][0]);
      while (keys_.next() != '\n') {
      }
      if (servo.partner >= 0) drive(servo.partner, 0);
      const int before = pulses_[i][0];
      nudge(i, 0);
      pulses_[i][1] += pulses_[i][0] - before;
      if (servo.partner >= 0) {
        drive(servo.partner, pulses_[servo.partner][0]);
        std::puts("Both sides are on now. If they hum, nudge until it's quietest.");
        nudge(i, 0);
      }
      store(i);
    }
  }

  void fine() {
    std::puts("The arm goes to its first pose now. Hold it loosely, then press Enter.\n");
    while (keys_.next() != '\n') {
    }
    for (int i = 0; i < int(servos.size()); i++) {
      drive(i, pulses_[i][0]);
      usleep(100000);
    }
    for (int i = 0; i < int(servos.size()); i++) {
      const Servo& servo = servos[i];
      if (servo.partner >= 0) continue;
      const int other = i + 1 < int(servos.size()) && servos[i + 1].partner == i ? i + 1 : -1;
      std::printf("%s: nudge until %s.\n", servo.name, poses[servo.joint][1]);
      glide(i, other, 0, 1);
      nudge(i, 1, other);
      store(i);
      if (other >= 0) store(other);
      glide(i, other, 1, 0);
    }
  }

 private:
  void drive(int servo, int us) { nano_.ask("u " + std::to_string(servo) + " " + std::to_string(us)); }

  void glide(int servo, int other, int from, int to) {
    for (int k = 1; k <= 40; k++) {
      drive(servo, pulses_[servo][from] + (pulses_[servo][to] - pulses_[servo][from]) * k / 40);
      if (other >= 0) drive(other, pulses_[other][from] + (pulses_[other][to] - pulses_[other][from]) * k / 40);
      usleep(25000);
    }
  }

  void nudge(int servo, int pose, int other = -1) {
    std::puts("  a d  one degree      A D  five degrees      Enter  it matches");
    while (true) {
      drive(servo, pulses_[servo][pose]);
      if (other >= 0) drive(other, pulses_[other][pose]);
      const char key = keys_.next();
      int change = 0;
      if (key == '\n') break;
      if (key == 'a') change = -11;
      if (key == 'd') change = 11;
      if (key == 'A') change = -55;
      if (key == 'D') change = 55;
      pulses_[servo][pose] += change;
      if (other >= 0) pulses_[other][pose] -= change;
    }
    std::printf("  saved: %d microseconds\n\n", pulses_[servo][pose]);
  }

  void store(int servo) {
    nano_.ask("c " + std::to_string(servo) + " " + std::to_string(pulses_[servo][0]) + " " + std::to_string(pulses_[servo][1]));
    nano_.ask("s");
  }

  Nano nano_;
  Keys keys_;
  std::array<std::array<int, 2>, 9> pulses_;
};
}  // namespace

int main(int argc, char** argv) {
  std::string port;
  bool fine = false;
  for (int i = 1; i < argc; i++) {
    if (argv[i][0] == '/')
      port = argv[i];
    else
      fine = true;
  }
  Calibrator calibrator(port);
  fine ? calibrator.fine() : calibrator.rough();
  std::puts("Done. Keep holding the arm: the servos switch off now.");
}
