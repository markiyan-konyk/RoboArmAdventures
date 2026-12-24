#include "arm.h"

#include <algorithm>
#include <cmath>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <random>
#include <thread>
#include <poll.h>
#include "fail.h"

namespace {
volatile std::sig_atomic_t stop = 0;
}

Arm::Arm(int argc, char** argv, const std::string& scene) {
  bool window = true, real = false, webcam = false;
  std::string video, port;
  for (int i = 1; i < argc; i++) {
    const std::string word = argv[i];
    if (word == "--headless") {
      window = false;
    } else if (word == "--crooked") {
      std::mt19937 random(std::random_device{}());
      std::puts("Crooked, in degrees:");
      for (double& angle : crooked_) {
        angle = std::uniform_real_distribution<>(-2.5, 2.5)(random) * kDeg;
        std::printf(" %.1f", angle / kDeg);
      }
      std::puts("");
    } else if (word == "--webcam") {
      webcam = true;
    } else if (word == "--video" && i + 1 < argc) {
      video = argv[++i];
      window = false;
    } else if (word == "--real") {
      real = true;
      if (i + 1 < argc && argv[i + 1][0] == '/') port = argv[++i];
    } else {
      args.push_back(word);
    }
  }

  char error[500] = "";
  model = mj_loadXML((ROBOT_DIR + scene).c_str(), nullptr, error, sizeof error);
  if (!model) fail(error);
  data = mj_makeData(model);

  if (real) {
    nano_ = std::make_unique<Nano>(port);
    q = nano_->pose();
    nano_->on();
  }
  sent_ = q;
  for (size_t j = 0; j < q.size(); j++) data->qpos[j] = data->ctrl[j] = q[j] + crooked_[j];
  mj_forward(model, data);

  if (window || webcam || !video.empty()) view = std::make_unique<View>(model, window, video, webcam);
  paced_ = window || real;
  next_ = std::chrono::steady_clock::now();
  std::signal(SIGINT, [](int) { stop = 1; });
  if (real) move(kHome, 2);
}

Arm::~Arm() {
  park();
  view.reset();
  mj_deleteData(data);
  mj_deleteModel(model);
}

// Goes home and lets go.
void Arm::park() {
  if (!nano_ || parking_) return;
  parking_ = true;
  broken = {};
  move(kHome, 2);
  nano_->off();
}

void Arm::step(const Joints& goal) {
  for (size_t j = 0; j < q.size(); j++) {
    q[j] = std::clamp(goal[j], kLowest[j], kHighest[j]);
    if (!broken[j]) sent_[j] += std::clamp(q[j] - sent_[j], -kFastest, kFastest);
    data->ctrl[j] = sent_[j] + crooked_[j];
  }
  if (nano_) nano_->send(sent_);
  const double end = data->time + kTick - model->opt.timestep / 2;
  while (data->time < end) mj_step(model, data);
  if (view) view->draw(data, marks, caption);
  if (paced_) {
    next_ = std::max(next_ + std::chrono::microseconds(20000), std::chrono::steady_clock::now() - std::chrono::milliseconds(100));
    std::this_thread::sleep_until(next_);
  }
  if (!parking_ && (stop || (view && view->closed()))) {
    park();
    view.reset();
    std::exit(0);
  }
}

// Starts and stops gently.
void Arm::move(const Joints& goal, double seconds) {
  const Joints from = q;
  const int ticks = std::max(1, int(std::lround(seconds / kTick)));
  for (int i = 1; i <= ticks; i++) {
    const double t = double(i) / ticks, k = t * t * t * (10 - 15 * t + 6 * t * t);
    Joints now;
    for (size_t j = 0; j < now.size(); j++) now[j] = from[j] + (goal[j] - from[j]) * k;
    step(now);
  }
}

void Arm::wait(const std::string& message) {
  if (!nano_) return;
  std::printf("%s Then press Enter.\n", message.c_str());
  pollfd keyboard{0, POLLIN, 0};
  while (poll(&keyboard, 1, 0) <= 0) step(q);
  std::string line;
  std::getline(std::cin, line);
}

void Arm::film(double x, double z, double distance, double angle, double tilt) {
  if (!view) return;
  view->camera.lookat[0] = x;
  view->camera.lookat[2] = z;
  view->camera.distance = distance;
  view->camera.azimuth = angle;
  view->camera.elevation = tilt;
}

const double* Arm::site(const std::string& name) const {
  return data->site_xpos + 3 * mj_name2id(model, mjOBJ_SITE, name.c_str());
}
const double* Arm::body(const std::string& name) const {
  return data->xpos + 3 * mj_name2id(model, mjOBJ_BODY, name.c_str());
}

void Arm::place(const std::string& name, double x, double y, double yaw) {
  const int body = mj_name2id(model, mjOBJ_BODY, name.c_str()), joint = model->body_jntadr[body];
  const double height = model->geom_size[3 * model->body_geomadr[body] + 2];
  const double pose[7] = {x, y, height, std::cos(yaw / 2), 0, 0, std::sin(yaw / 2)};
  mju_copy(data->qpos + model->jnt_qposadr[joint], pose, 7);
  mju_zero(data->qvel + model->jnt_dofadr[joint], 6);
}
