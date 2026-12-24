#pragma once
#include <sstream>

// Lines of text from the Python programs in vision/, over UDP on this computer.
class Messages {
 public:
  explicit Messages(int port = 5005);
  ~Messages();
  Messages(const Messages&) = delete;
  Messages& operator=(const Messages&) = delete;

  bool next(std::istringstream& line);  // false if there's nothing new

 private:
  int socket_;
};
