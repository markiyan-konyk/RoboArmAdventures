#pragma once
#include <cstdio>
#include <cstdlib>
#include <string>

[[noreturn]] inline void fail(const std::string& reason) {
  std::fprintf(stderr, "%s\n", reason.c_str());
  std::exit(1);
}
