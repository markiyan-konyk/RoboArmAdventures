#pragma once
#include <string>
#include <vector>

// A small neural network: linear layers with ELUs in between. learning/network.py writes the file.
class Network {
 public:
  explicit Network(const std::string& file);
  std::vector<float> operator()(std::vector<float> x) const;

  std::vector<float> extra;  // whatever else was saved with it

 private:
  struct Layer {
    int inputs, outputs;
    std::vector<float> weights, bias;
  };
  std::vector<Layer> layers_;
};
