#pragma once
#include <cstdio>
#include <cstddef>
extern "C" int lift_session_mark(const char*) __attribute__((weak));
namespace T791 {
// Constructor-thread only; no guest or compiler worker has started.
struct Progress {
 size_t total{}, done{}, prepared{}, rejected{}, failed{};
 void Emit(const char* phase) const {
  char line[384];
  std::snprintf(line,sizeof line,"CACHE_PREP phase=%s keys=%zu/%zu prepared=%zu rejected=%zu failed=%zu uncovered=unknown fallback=enabled",phase,done,total,prepared,rejected,failed);
  std::fprintf(stderr,"%s\n",line);std::fflush(stderr);
  if(lift_session_mark)lift_session_mark(line);
 }
};
inline Progress progress;
}
