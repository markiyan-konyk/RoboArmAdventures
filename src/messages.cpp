#include "messages.h"

#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>
#include "fail.h"

Messages::Messages(int port) : socket_(socket(AF_INET, SOCK_DGRAM | SOCK_NONBLOCK, 0)) {
  sockaddr_in address{};
  address.sin_family = AF_INET;
  address.sin_port = htons(port);
  address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  if (bind(socket_, reinterpret_cast<sockaddr*>(&address), sizeof address) < 0)
    fail("Port " + std::to_string(port) + " is taken. Is another demo still running?");
}

Messages::~Messages() {
  close(socket_);
}

void Messages::tell(const std::string& line) {
  sockaddr_in address{};
  address.sin_family = AF_INET;
  address.sin_port = htons(5006);
  address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  sendto(socket_, line.data(), line.size(), 0, reinterpret_cast<sockaddr*>(&address), sizeof address);
}

bool Messages::next(std::istringstream& line) {
  char text[2048];
  const ssize_t size = recv(socket_, text, sizeof text, 0);
  if (size <= 0) return false;
  line = std::istringstream(std::string(text, size));
  return true;
}
