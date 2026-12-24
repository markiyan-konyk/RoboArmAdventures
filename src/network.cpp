#include "network.h"

#include <cmath>
#include <cstdint>
#include <fstream>
#include "fail.h"

namespace {
class File {
 public:
  explicit File(const std::string& name) : name_(name), file_(name, std::ios::binary) {}
  ~File() {
    if (!file_) fail("Can't read " + name_ + ".");
  }

  int number() {
    std::int32_t n = 0;
    file_.read(reinterpret_cast<char*>(&n), sizeof n);
    return n;
  }
  std::vector<float> numbers(size_t count) {
    std::vector<float> all(count);
    file_.read(reinterpret_cast<char*>(all.data()), std::streamsize(count * sizeof(float)));
    return all;
  }
  Linear linear(int inputs, int outputs) {
    Linear layer{inputs, outputs, numbers(size_t(inputs) * outputs), {}};
    layer.bias = numbers(outputs);
    return layer;
  }

 private:
  std::string name_;
  std::ifstream file_;
};

void elu(std::vector<float>& x) {
  for (float& v : x)
    if (v < 0) v = std::expm1(v);
}

float sigmoid(float x) {
  return 1 / (1 + std::exp(-x));
}
}  // namespace

std::vector<float> Linear::operator()(const std::vector<float>& x) const {
  std::vector<float> y = bias;
  for (int o = 0; o < outputs; o++)
    for (int i = 0; i < inputs; i++) y[o] += weights[size_t(o) * inputs + i] * x[i];
  return y;
}

Network::Network(const std::string& name) {
  File file(name);
  std::vector<int> sizes(1 + file.number());
  for (int& size : sizes) size = file.number();
  for (size_t i = 0; i + 1 < sizes.size(); i++) layers_.push_back(file.linear(sizes[i], sizes[i + 1]));
  extra = file.numbers(file.number());
}

std::vector<float> Network::operator()(std::vector<float> x) const {
  for (const Linear& layer : layers_) {
    x = layer(x);
    if (&layer != &layers_.back()) elu(x);
  }
  return x;
}

Recurrent::Recurrent(const std::string& name) {
  File file(name);
  const int inputs = file.number(), size = file.number(), outputs = file.number();
  in_ = file.linear(inputs, size);
  from_input_ = file.linear(size, 3 * size);
  from_memory_ = file.linear(size, 3 * size);
  out_ = file.linear(size, outputs);
  memory_.resize(size);
}

std::vector<float> Recurrent::operator()(const std::vector<float>& x) {
  std::vector<float> seen = in_(x);
  elu(seen);
  const std::vector<float> a = from_input_(seen), b = from_memory_(memory_);
  const size_t n = memory_.size();
  for (size_t i = 0; i < n; i++) {
    const float reset = sigmoid(a[i] + b[i]), keep = sigmoid(a[n + i] + b[n + i]);
    const float fresh = std::tanh(a[2 * n + i] + reset * b[2 * n + i]);
    memory_[i] = keep * memory_[i] + (1 - keep) * fresh;
  }
  std::vector<float> y = out_(memory_);
  for (float& v : y) v = std::tanh(v);
  return y;
}
