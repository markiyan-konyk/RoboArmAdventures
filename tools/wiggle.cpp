// Checks the wiring: swings one servo at a time, a little, around the middle of its range.
#include <cstdio>
#include <string>
#include <unistd.h>
#include "nano.h"

int main(int argc, char** argv) {
  const char* servos[9] = {"base",  "shoulder, left", "shoulder, right", "elbow, left", "elbow, right", "forearm",
                           "wrist", "tool",           "gripper"};
  Nano nano(argc > 1 ? argv[1] : "");
  std::puts("Hold the arm loosely, upper arm up. Enter swings a servo and goes on to the next one.\n");
  for (int i = 0; i < 9; i++) {
    std::printf("channel %2d: %s ", 3 + i, servos[i]);
    std::fflush(stdout);
    if (std::getchar() == EOF) break;
    const std::string pulse = "u " + std::to_string(i) + " ";
    for (int us : {0, 100, -100, 0}) {
      nano.ask(pulse + std::to_string(1500 + us));
      usleep(300000);
    }
    nano.ask(pulse + "0");
  }
}
