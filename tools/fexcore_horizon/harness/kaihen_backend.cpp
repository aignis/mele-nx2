// SPDX-License-Identifier: MIT
// kaiHEN backend for FEXCore::Allocator::JITBackendOps (see FEXCore/Utils/HorizonJIT.h).
//
// libounce's Jit API on a kaiHEN host ("persistent alias"): jitGetRxAddr() is the executed mapping, jitGetRwAddr() is a
// *staging* buffer in this process. Bytes only reach the RX mapping when published through RO. Publish tries the range
// API (kaihenJitPublishRanges, one RO request per range) and, if RO refuses it, falls back to the whole-buffer publish of
// jitTransitionToExecutable (+ back to writable), which is what the JIT probe uses. Every outcome is counted in
// fexhz_publish_stats and the first of each kind is logged, so the result is visible with or without an SD log.
//
// STATUS: the JIT Horizon v2 probe passed ARENA_OK, THREAD_OK value=42 and RECYCLE_OK on the console, and its SD log was recovered.
// Range publication still needs a console run. Single executing thread only.
#include <switch.h>
#include <kaihen.h>

#include <FEXCore/Utils/HorizonJIT.h>

#include <cstdio>

#include "fexhz_stats.h"

extern "C" void fexhz_backend_log(const char* line); // provided by the NRO shell

namespace {
using FEXCore::Allocator::JITRegion;

fexhz_publish_stats Stats {};

void Logf(const char* Fmt, unsigned long long A = 0, unsigned long long B = 0, unsigned long long C = 0) {
  char Line[192];
  snprintf(Line, sizeof(Line), Fmt, A, B, C);
  fexhz_backend_log(Line);
}

bool UseRanges = true;

bool Allocate(JITRegion* Out, size_t Size) {
  auto* J = new Jit {};
  Result Rc = jitCreate(J, Size);
  if (R_FAILED(Rc)) {
    if (!Stats.create_fail++) {
      Stats.create_fail_rc = Rc;
    }
    Logf("JIT_FAIL jitCreate size=%llu rc=0x%llx", Size, Rc);
    delete J;
    return false;
  }
  Rc = jitTransitionToWritable(J);
  if (R_FAILED(Rc)) {
    if (!Stats.create_fail++) {
      Stats.create_fail_rc = Rc;
    }
    Logf("JIT_FAIL jitTransitionToWritable rc=0x%llx", Rc);
    jitClose(J);
    delete J;
    return false;
  }
  ++Stats.create_ok;
  Out->Rx = static_cast<uint8_t*>(jitGetRxAddr(J));
  Out->Rw = static_cast<uint8_t*>(jitGetRwAddr(J));
  Out->Size = Size;
  Out->Backend = J;
  Logf("JIT_OK size=%llu rx=0x%llx rw=0x%llx", Size, (unsigned long long)Out->Rx, (unsigned long long)Out->Rw);
  return true;
}

void Free(JITRegion* R) {
  auto* J = static_cast<Jit*>(R->Backend);
  if (J) {
    jitClose(J);
    delete J;
  }
  R->Backend = nullptr;
}

bool Publish(const JITRegion* R, size_t Offset, size_t Size) {
  auto* J = static_cast<Jit*>(R->Backend);
  if (UseRanges) {
    KaihenJitRange Range {Offset, Size};
    const Result Rc = kaihenJitPublishRanges(J, &Range, 1);
    if (R_SUCCEEDED(Rc)) {
      if (!Stats.ranges_ok++) {
        Logf("PUBLISH_RANGES_OK first offset=0x%llx size=%llu", Offset, Size);
      }
      Stats.mode = 1;
      return true;
    }
    if (!Stats.ranges_fail++) {
      Stats.ranges_fail_rc = Rc;
    }
    Logf("PUBLISH_RANGES_FAIL rc=0x%llx -> whole-buffer fallback from now on", Rc);
    UseRanges = false;
  }
  // Whole buffer: publishes all of the staging buffer, leaves the RX view mapped, then back to the writable state.
  Result Rc = jitTransitionToExecutable(J);
  if (R_FAILED(Rc)) {
    if (!Stats.full_fail++) {
      Stats.full_fail_rc = Rc;
    }
    Logf("PUBLISH_FULL_FAIL jitTransitionToExecutable rc=0x%llx", Rc);
    return false;
  }
  Rc = jitTransitionToWritable(J);
  if (R_FAILED(Rc)) {
    if (!Stats.full_fail++) {
      Stats.full_fail_rc = Rc;
    }
    Logf("PUBLISH_FULL_FAIL jitTransitionToWritable(after publish) rc=0x%llx", Rc);
    return false;
  }
  if (!Stats.full_ok++) {
    Logf("PUBLISH_FULL_OK first");
  }
  Stats.mode = 2;
  return true;
}

const FEXCore::Allocator::JITBackendOps Ops {Allocate, Free, Publish};
} // namespace

const FEXCore::Allocator::JITBackendOps* fexhz_kaihen_backend() {
  return &Ops;
}

extern "C" const fexhz_publish_stats* fexhz_backend_stats(void) {
  return &Stats;
}
