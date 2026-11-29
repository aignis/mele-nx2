#include "lift_instrumentation.h"
#include "t31_metrics.h"
#include "t63_submit_gate.h"
#include "t662_eos.h"
#include "t577_progress.h"
#include <mutex>
#include <chrono>
#include <thread>
#include <cstring>
#include <string>
#include <cassert>
namespace T32 {inline std::atomic<uint64_t> image_bytes{};}
unsigned vma_calls;std::string fatal_text;
extern "C" uint64_t t33_cached_vma(){++vma_calls;return 100;}
extern "C" uint64_t t33_active_bytes(){return 12;}
extern "C" uint64_t t32_pending_bytes(){return 4;}
extern "C" int lift_session_fatal_write(const char*s,unsigned long n){fatal_text.assign(s,n);return 1;}
extern "C" void t8_diag_reset(){}
