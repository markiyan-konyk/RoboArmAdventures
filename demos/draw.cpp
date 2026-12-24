// Write a word with a pen held in the gripper:  draw HELLO
// Or follow strokes from a file, one per line, as x y pairs from 0 to 1:  draw face.txt
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>
#include "arm.h"
#include "ik.h"
#include "letters.h"

using Point = std::array<double, 2>;
using Stroke = std::vector<Point>;

constexpr double kPen = 0.025;  // how far the pen sticks out of the fingers
constexpr double kLift = 0.006;
constexpr double kSpeed = 0.045;               // metres a second
constexpr double kNear = 0.066, kFar = 0.117;  // how close and how far out the pen gets
constexpr double kWidth = 0.13, kHeight = 0.05;

std::vector<Stroke> write(const std::string& word) {
  std::vector<Stroke> all;
  for (size_t i = 0; i < word.size(); i++) {
    std::istringstream letter(strokes(char(std::toupper(word[i]))));
    for (std::string points; letter >> points;) {
      Stroke stroke;
      for (size_t k = 0; k + 1 < points.size(); k += 2) stroke.push_back({5.5 * double(i) + points[k] - '0', double(points[k + 1] - '0')});
      all.push_back(stroke);
    }
  }
  return all;
}

std::vector<Stroke> read(const std::string& path) {
  std::vector<Stroke> all;
  std::ifstream file(path);
  for (std::string line; std::getline(file, line);) {
    std::istringstream numbers(line);
    Stroke stroke;
    for (Point p; numbers >> p[0] >> p[1];) stroke.push_back(p);
    if (stroke.size() > 1) all.push_back(stroke);
  }
  return all;
}

// Fits the drawing on the paper, as far out as the arm can reach, right way up for whoever sits in front.
void fit(std::vector<Stroke>& all) {
  Point low = {1e9, 1e9}, high = {-1e9, -1e9};
  for (const Stroke& stroke : all)
    for (const Point& p : stroke)
      for (int i = 0; i < 2; i++) {
        low[i] = std::min(low[i], p[i]);
        high[i] = std::max(high[i], p[i]);
      }
  const double w = std::max(1e-9, high[0] - low[0]), h = std::max(1e-9, high[1] - low[1]);
  const auto edge = [&](double scale) { return std::sqrt(kFar * kFar - scale * w * scale * w / 4); };
  double scale = std::min(kWidth / w, kHeight / h);
  while (edge(scale) - scale * h < kNear) scale *= 0.99;
  for (Stroke& stroke : all)
    for (Point& p : stroke) p = {edge(scale) - scale * (p[1] - low[1]), scale * (p[0] - (low[0] + high[0]) / 2)};
}

int main(int argc, char** argv) {
  Arm arm(argc, argv, "table.xml");
  Ik ik(arm.model);
  const std::string what = arm.args.empty() ? "HELLO" : arm.args[0];
  std::vector<Stroke> drawing = std::filesystem::exists(what) ? read(what) : write(what);
  fit(drawing);

  Joints q = degrees({0, 60, -60, 0, -80, 0, 30});
  Point pen = drawing[0][0];
  const auto to = [&](double x, double y, double z) {
    if (!ik.solve(above_table(x, y, kPen + z), q)) std::printf("out of reach: %.0f %.0f mm\n", x * 1000, y * 1000);
  };
  const auto show = [&](bool ink, const Point& from, const Point& to) {
    const double* tip = arm.site("tip");
    const Mark body{{tip[0], tip[1], tip[2] - kPen}, {tip[0], tip[1], tip[2] + 0.06}, 0.004, {0.2f, 0.25f, 0.35f, 1}};
    if (arm.marks.empty()) arm.marks.push_back(body);
    arm.marks[0] = body;
    if (ink) arm.marks.push_back({{from[0], from[1], 0.0005}, {to[0], to[1], 0.0005}, 0.0007, {0.1f, 0.2f, 0.75f, 1}});
  };

  to(pen[0], pen[1], 0);
  arm.move(q, 2);
  arm.wait("Put the pen between the fingers, its tip on the paper.");
  q[6] = 0;
  arm.move(q, 0.5);
  for (const Stroke& stroke : drawing) {
    // Lift, travel, lower, then draw.
    std::vector<std::array<double, 3>> path = {
        {pen[0], pen[1], kLift}, {stroke[0][0], stroke[0][1], kLift}, {stroke[0][0], stroke[0][1], 0}};
    for (const Point& p : stroke) path.push_back({p[0], p[1], 0});
    std::array<double, 3> at = {pen[0], pen[1], 0};
    for (const auto& next : path) {
      const double length = std::hypot(next[0] - at[0], next[1] - at[1], next[2] - at[2]);
      const int steps = std::max(1, int(std::ceil(length / kSpeed / kTick)));
      const auto from = at;
      for (int i = 1; i <= steps; i++) {
        std::array<double, 3> p;
        for (int a = 0; a < 3; a++) p[a] = from[a] + (next[a] - from[a]) * i / steps;
        to(p[0], p[1], p[2]);
        show(at[2] == 0 && p[2] == 0, {at[0], at[1]}, {p[0], p[1]});
        arm.step(q);
        at = p;
      }
    }
    pen = stroke.back();
  }
  to(pen[0], pen[1], kLift);
  arm.move(q, 1);
  arm.marks.erase(arm.marks.begin());
  arm.wait("Hold the pen.");
  arm.move(kHome, 2);
  arm.hold(2);
}
