#pragma once
#include <array>
#include <cstdio>
#include <string>
#include <vector>
#include <GLFW/glfw3.h>
#include <mujoco/mujoco.h>

// Extra shapes drawn over the scene.
struct Mark {
  std::array<double, 3> from, to;  // the same point for a ball
  double radius;
  std::array<float, 4> color;
};

// A window on the simulation, or a video file.
class View {
 public:
  View(mjModel* model, bool window, const std::string& video, bool webcam);
  ~View();
  View(const View&) = delete;
  View& operator=(const View&) = delete;

  void draw(mjData* data, const std::vector<Mark>& marks, const std::string& caption);
  bool closed() const { return glfwWindowShouldClose(window_); }
  bool pressed(int key) const { return glfwGetKey(window_, key) == GLFW_PRESS; }

  mjvCamera camera;

 private:
  void mouse(double x, double y);
  void draw_webcam(mjData* data);

  mjModel* model_;
  bool hidden_, webcam_;
  GLFWwindow* window_;
  mjvOption option_;
  mjvScene scene_;
  mjrContext context_;
  FILE* video_ = nullptr;
  int frame_ = 0;
  std::vector<unsigned char> pixels_;
  double mouse_x_ = 0, mouse_y_ = 0;
};
