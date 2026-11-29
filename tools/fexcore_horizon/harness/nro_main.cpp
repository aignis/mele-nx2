// SPDX-License-Identifier: MIT
// NRO shell for the FEXCore Horizon harness. Runs fexhz_run_mov() on a 4 MiB thread, logs to sdmc:/fexcore-harness.log
// and to the screen, then waits for + (60 s max). Lines of the log:
//   JIT_OK / JIT_FAIL / JIT_WARN   kaiHEN backend (see kaihen_backend.cpp)
//   guest window / context / core / thread / ExecuteThread / OK gprN / DIFF gprN   harness stages
//   PASS mov.asm or FAIL mov.asm   final verdict
#include <switch.h>

#include <FEXCore/Utils/HorizonJIT.h>

#include <pthread.h>
#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "fexhz_harness.h"

const FEXCore::Allocator::JITBackendOps* fexhz_kaihen_backend();

static FILE* g_log;

extern "C" void fexhz_backend_log(const char* line) {
  printf("%s\n", line);
  if (g_log) {
    fputs(line, g_log);
    fputc('\n', g_log);
    fflush(g_log);
  }
  consoleUpdate(nullptr);
}

static void LogLine(void*, const char* line) {
  fexhz_backend_log(line);
}

struct RunArgs {
  int rc {-1};
  fexhz_result result {};
};

static void* RunThread(void* p) {
  auto* a = static_cast<RunArgs*>(p);
  a->rc = fexhz_run_mov(LogLine, nullptr, &a->result);
  return nullptr;
}

static void WaitExit(PadState* pad) {
  fexhz_backend_log("pulsa + para salir");
  for (unsigned i = 0; i < 60 * 60; ++i) {
    padUpdate(pad);
    if (padGetButtonsDown(pad) & HidNpadButton_Plus) {
      break;
    }
    consoleUpdate(nullptr);
    svcSleepThread(1000000000ll / 60);
  }
}

int main() {
  PadState pad;
  consoleInit(nullptr);
  padConfigureInput(1, HidNpadStyleSet_NpadStandard);
  padInitializeDefault(&pad);
  (void)nxlinkStdio();

  if (R_SUCCEEDED(fsdevMountSdmc())) {
    g_log = fopen("sdmc:/fexcore-harness.log", "wb");
  }
  fexhz_backend_log("FEXCore Horizon harness: mov.asm (x86-64, 1 hilo, codigo inmutable)");
  fexhz_backend_log("base FEX macOS 957754da7c8a80cc77b1956b62fc957a25664d23");

  FEXCore::Allocator::SetJITBackend(fexhz_kaihen_backend());

  RunArgs args;
  pthread_attr_t attr;
  pthread_attr_init(&attr);
  pthread_attr_setstacksize(&attr, 4 * 1024 * 1024);
  pthread_t th;
  if (pthread_create(&th, &attr, RunThread, &args) != 0) {
    fexhz_backend_log("FAIL pthread_create (4 MiB stack)");
  } else {
    pthread_join(th, nullptr);
    char line[160];
    snprintf(line, sizeof(line), "stage=%d matched=%d mismatched=%d ran_to_hlt=%d rip_after=0x%llx rc=%d", args.result.stage,
             args.result.matched, args.result.mismatched, args.result.ran_to_hlt, (unsigned long long)args.result.rip_after, args.rc);
    fexhz_backend_log(line);
  }
  pthread_attr_destroy(&attr);

  WaitExit(&pad);
  if (g_log) {
    fclose(g_log);
  }
  consoleExit(nullptr);
  return 0;
}
