#include "view.h"

#include <filesystem>
#include <fstream>
#include "fail.h"

namespace {
constexpr int kWidth = 1280, kHeight = 960;
constexpr int kWebcamWidth = 960, kWebcamHeight = 720;
const std::string kWebcamFile = "/dev/shm/arm_webcam.ppm";
}  // namespace

View::View(mjModel* model, bool window, const std::string& video, bool webcam) : model_(model), hidden_(!window), webcam_(webcam) {
  if (!glfwInit()) fail("No display. Add --headless.");
  glfwWindowHint(GLFW_VISIBLE, window);
  glfwWindowHint(GLFW_SAMPLES, 4);
  window_ = glfwCreateWindow(kWidth, kHeight, "arm", nullptr, nullptr);
  if (!window_) fail("No display. Add --headless.");
  glfwMakeContextCurrent(window_);
  glfwSwapInterval(0);
  glfwSetWindowUserPointer(window_, this);
  glfwSetCursorPosCallback(window_,
                           [](GLFWwindow* w, double x, double y) { static_cast<View*>(glfwGetWindowUserPointer(w))->mouse(x, y); });
  glfwSetScrollCallback(window_, [](GLFWwindow* w, double, double dy) {
    View* view = static_cast<View*>(glfwGetWindowUserPointer(w));
    mjv_moveCamera(view->model_, mjMOUSE_ZOOM, 0, -0.05 * dy, &view->camera);
  });

  mjv_defaultFreeCamera(model, &camera);
  mjv_defaultOption(&option_);
  mjv_defaultScene(&scene_);
  mjr_defaultContext(&context_);
  mjv_makeScene(model, &scene_, 5000);
  mjr_makeContext(model, &context_, mjFONTSCALE_150);

  if (video.empty()) return;
  mjr_setBuffer(mjFB_OFFSCREEN, &context_);
  pixels_.resize(3 * kWidth * kHeight);
  const std::string command = "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s " + std::to_string(kWidth) + "x" + std::to_string(kHeight) +
                              " -r 25 -i - -vf vflip -pix_fmt yuv420p -crf 18 '" + video + "'";
  video_ = popen(command.c_str(), "w");
}

View::~View() {
  if (video_) pclose(video_);
  mjr_freeContext(&context_);
  mjv_freeScene(&scene_);
  glfwDestroyWindow(window_);
}

void View::mouse(double x, double y) {
  const double dx = (x - mouse_x_) / kHeight, dy = (y - mouse_y_) / kHeight;
  mouse_x_ = x;
  mouse_y_ = y;
  if (glfwGetMouseButton(window_, GLFW_MOUSE_BUTTON_LEFT)) mjv_moveCamera(model_, mjMOUSE_ROTATE_V, dx, dy, &camera);
  if (glfwGetMouseButton(window_, GLFW_MOUSE_BUTTON_RIGHT)) mjv_moveCamera(model_, mjMOUSE_MOVE_V, dx, dy, &camera);
}

// What a webcam would see, as a picture file.
void View::draw_webcam(mjData* data) {
  mjvCamera webcam;
  mjv_defaultCamera(&webcam);
  webcam.type = mjCAMERA_FIXED;
  webcam.fixedcamid = mj_name2id(model_, mjOBJ_CAMERA, "webcam");
  mjv_updateCamera(model_, data, &webcam, &scene_);
  mjr_setBuffer(mjFB_OFFSCREEN, &context_);
  const mjrRect area{0, 0, kWebcamWidth, kWebcamHeight};
  mjr_render(area, &scene_, &context_);
  std::vector<char> pixels(3 * kWebcamWidth * kWebcamHeight);
  mjr_readPixels(reinterpret_cast<unsigned char*>(pixels.data()), nullptr, area, &context_);

  std::ofstream file(kWebcamFile + ".new", std::ios::binary);
  file << "P6 " << kWebcamWidth << " " << kWebcamHeight << " 255\n";
  for (int row = kWebcamHeight - 1; row >= 0; row--) file.write(&pixels[3 * kWebcamWidth * row], 3 * kWebcamWidth);
  file.close();
  std::filesystem::rename(kWebcamFile + ".new", kWebcamFile);

  if (!video_) mjr_setBuffer(mjFB_WINDOW, &context_);
  mjv_updateCamera(model_, data, &camera, &scene_);
}

void View::draw(mjData* data, const std::vector<Mark>& marks, const std::string& caption) {
  const int frame = frame_++;
  if (video_ && frame % 2) return;
  if (hidden_ && !video_ && frame % 4) return;
  mjv_updateScene(model_, data, &option_, nullptr, &camera, mjCAT_ALL, &scene_);
  for (const Mark& mark : marks) {
    if (scene_.ngeom == scene_.maxgeom) break;
    mjvGeom* geom = &scene_.geoms[scene_.ngeom++];
    const double size[3] = {mark.radius, mark.radius, mark.radius};
    if (mark.from == mark.to) {
      mjv_initGeom(geom, mjGEOM_SPHERE, size, mark.from.data(), nullptr, mark.color.data());
    } else {
      mjv_initGeom(geom, mjGEOM_CAPSULE, size, nullptr, nullptr, mark.color.data());
      mjv_connector(geom, mjGEOM_CAPSULE, mark.radius, mark.from.data(), mark.to.data());
    }
  }

  if (webcam_ && frame % 4 == 0) draw_webcam(data);
  if (hidden_ && !video_) return;
  mjrRect area{0, 0, kWidth, kHeight};
  if (!video_) glfwGetFramebufferSize(window_, &area.width, &area.height);
  mjr_render(area, &scene_, &context_);
  if (!caption.empty()) mjr_overlay(mjFONT_BIG, mjGRID_TOPLEFT, area, caption.c_str(), nullptr, &context_);
  if (video_) {
    mjr_readPixels(pixels_.data(), nullptr, area, &context_);
    fwrite(pixels_.data(), 1, pixels_.size(), video_);
  } else {
    glfwSwapBuffers(window_);
  }
  glfwPollEvents();
}
