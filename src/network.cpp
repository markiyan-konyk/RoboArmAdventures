#include "network.h"

#include <cmath>
#include <cstdint>
#include <fstream>
#include "fail.h"

Network::Network(const std::string& name) {
  std::ifstream file(name, std::ios::binary);
  if (!file) fail("Can't open " + name + ".");
  const auto number = [&] {
    std::int32_t n = 0;
    file.read(reinterpret_cast<char*>(&n), 4);
    return int(n);
  };
  const auto numbers = [&](size_t count) {
    std::vector<float> all(count);
    file.read(reinterpret_cast<char*>(all.data()), std::streamsize(4 * count));
    return all;
  };
  layers_.resize(number());
  int size = number();
  for (Layer& layer : layers_) {
    layer.inputs = size;
    size = layer.outputs = number();
  }
  for (Layer& layer : layers_) {
    layer.weights = numbers(size_t(layer.inputs) * layer.outputs);
    layer.bias = numbers(layer.outputs);
  }
  extra = numbers(number());
  if (!file) fail(name + " is cut short.");
}

std::vector<float> Network::operator()(std::vector<float> x) const {
  for (const Layer& layer : layers_) {
    std::vector<float> y = layer.bias;
    for (int o = 0; o < layer.outputs; o++) {
      const float* row = &layer.weights[size_t(o) * layer.inputs];
      for (int i = 0; i < layer.inputs; i++) y[o] += row[i] * x[i];
      if (&layer != &layers_.back() && y[o] < 0) y[o] = std::expm1(y[o]);
    }
    x = std::move(y);
  }
  return x;
}
