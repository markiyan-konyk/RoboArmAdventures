#include "mood.h"

#include <algorithm>
#include <cmath>
#include "fail.h"

namespace {
// The same as in learning/moods.py.
constexpr int kPast = 8, kFuture = 16, kChannels = 7;
constexpr int kKeep = 8;    // frames used of each piece, before it thinks again
constexpr int kTicks = 4;   // ticks in a frame
constexpr int kSteps = 10;  // from noise to motion
constexpr float kGuidance = 2;
}  // namespace

Mood::Mood(const std::string& file, unsigned seed) : network_(file), random_(seed) {
  if (network_.extra.size() != 2 * kChannels) fail(file + " isn't a mood network.");
}

const std::vector<std::string>& Mood::names() {
  static const std::vector<std::string> all = {"calm",    "happy",  "sad",     "angry", "tired", "proud",  "shy",
                                               "playful", "lively", "musical", "old",   "giant", "dancing"};
  return all;
}

int Mood::find(const std::string& name) {
  const auto at = std::find(names().begin(), names().end(), name);
  return at == names().end() ? -1 : int(at - names().begin());
}

// One step along the flow from noise to motion.
void Mood::think(int mood) {
  if (step_ == 0) {
    std::normal_distribution<float> noise;
    draft_.resize(kFuture * kChannels);
    for (float& x : draft_) x = noise(random_);
  }
  const bool known = !frames_.empty();
  std::vector<float> input = draft_;
  for (int i = 0; i < kPast; i++)
    for (int c = 0; c < kChannels; c++) input.push_back(known ? frames_[frames_.size() - kPast + i][c] : 0);
  input.push_back(known);
  const size_t moods = input.size();
  input.resize(moods + names().size(), 0);
  const float time = float(step_) / kSteps, pi = float(M_PI);
  input.push_back(time);
  for (int k : {1, 2, 4, 8}) {
    input.push_back(std::sin(k * pi * time));
    input.push_back(std::cos(k * pi * time));
  }

  // Leans a little extra towards the mood.
  const std::vector<float> without = network_(input);
  input[moods + mood] = 1;
  const std::vector<float> with = network_(input);
  for (size_t i = 0; i < draft_.size(); i++) draft_[i] += (without[i] + kGuidance * (with[i] - without[i])) / kSteps;

  if (++step_ < kSteps) return;
  step_ = 0;
  for (int i = 0; i < kKeep; i++) {
    frames_.emplace_back();
    std::copy_n(&draft_[i * kChannels], kChannels, frames_.back().begin());
  }
}

Mood::Motion Mood::next(int mood) {
  while (frames_.empty()) think(mood);
  if (int(frames_.size()) * kTicks - tick_ <= kSteps + 3 * kTicks) think(mood);

  // A smooth curve through the frames.
  const int i = tick_ / kTicks;
  const double t = double(tick_++ % kTicks) / kTicks;
  Motion motion;
  for (int c = 0; c < kChannels; c++) {
    const double a = frames_[std::max(i - 1, 0)][c], b = frames_[i][c], d = frames_[i + 1][c], e = frames_[i + 2][c];
    const double x = b + 0.5 * t * (d - a + t * (2 * a - 5 * b + 4 * d - e + t * (3 * (b - d) + e - a)));
    motion[c] = network_.extra[c] + network_.extra[kChannels + c] * x;
  }
  return motion;
}
