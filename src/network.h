#pragma once
#include <string>
#include <vector>

// Small neural networks. learning/network.py writes the files.

struct Linear {
  int inputs, outputs;
  std::vector<float> weights, bias;

  std::vector<float> operator()(const std::vector<float>& x) const;
};

// Linear layers with ELUs in between.
class Network {
 public:
  explicit Network(const std::string& file);
  std::vector<float> operator()(std::vector<float> x) const;

  std::vector<float> extra;  // whatever else was saved with it

 private:
  std::vector<Linear> layers_;
};

// A network with a memory: linear, ELU, gated recurrent unit, linear, tanh.
class Recurrent {
 public:
  explicit Recurrent(const std::string& file);
  std::vector<float> operator()(const std::vector<float>& x);
  void forget() { memory_.assign(memory_.size(), 0); }

 private:
  Linear in_, from_input_, from_memory_, out_;
  std::vector<float> memory_;
};
