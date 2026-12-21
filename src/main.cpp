#include <cstdlib>
#include <GLFW/glfw3.h>
#include "pick.h"
#include "sim.h"

int main() {
  Sim sim;
  if (!glfwInit()) return 1;
  GLFWwindow* window = glfwCreateWindow(1200, 800, "arm", nullptr, nullptr);
  if (!window) return 1;
  glfwMakeContextCurrent(window);
  glfwSwapInterval(0);

  mjvCamera camera;
  mjvOption option;
  mjvScene scene;
  mjrContext context;
  mjv_defaultFreeCamera(sim.m, &camera);
  mjv_defaultOption(&option);
  mjv_defaultScene(&scene);
  mjr_defaultContext(&context);
  mjv_makeScene(sim.m, &scene, 1000);
  mjr_makeContext(sim.m, &context, mjFONTSCALE_150);

  const double start = glfwGetTime() - sim.d->time;
  double drawn = -1;
  sim.on_step = [&] {
    if (sim.d->time - drawn < 1.0 / 60) return;
    drawn = sim.d->time;
    while (glfwGetTime() - start < drawn) glfwWaitEventsTimeout(0.001);
    mjrRect view{};
    glfwGetFramebufferSize(window, &view.width, &view.height);
    mjv_updateScene(sim.m, sim.d, &option, nullptr, &camera, mjCAT_ALL, &scene);
    mjr_render(view, &scene, &context);
    glfwSwapBuffers(window);
    glfwPollEvents();
    if (glfwWindowShouldClose(window)) std::exit(0);
  };
  pick(sim);
  Joints home;
  std::copy_n(sim.d->ctrl, home.size(), home.begin());
  while (true) sim.move(home, 1);
}
