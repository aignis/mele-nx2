// SPDX-License-Identifier: MIT
// NRO shell for the FEXCore Horizon harness. Runs fexhz_run_mov() on a 4 MiB thread and shows the verdict on screen.
//
// SD log pattern (from the corrected JIT probe, 5040d266): sdmc: is NOT mounted again (a second fsdevMountSdmc was the
// defect); fopen("sdmc:/fexcore-harness.log") is tried and, if it fails, LOG_WARN is shown and the run continues
// without a log. The result therefore never depends on the SD card: after the run the screen is cleared and the
// summary block is reprinted, so the last screen is enough to read the outcome.
//
// Summary block (also written to the log when it exists):
//   FEXHZ_PUBLISH  mode=ranges|full-fallback|none  ranges ok/fail  full ok/fail  first rc of each failure
//   FEXHZ_REGS     one OK/DIFF line per register, then matched/mismatched
//   FEXHZ_VERDICT  PASS | FAIL stage=N   (stage 0 none, 1 context, 2 core init, 3 thread, 4 executed, 5 compared)
#include <switch.h>

#include <FEXCore/Utils/HorizonJIT.h>

#include <pthread.h>

#include <cerrno>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "fexhz_harness.h"
#include "fexhz_stats.h"

const FEXCore::Allocator::JITBackendOps* fexhz_kaihen_backend();

static FILE* g_log;
static std::vector<std::string> g_lines;

extern "C" void fexhz_backend_log(const char* line) {
  if (g_lines.size() < 400) {
    g_lines.emplace_back(line);
  }
  printf("%s\n", line);
  if (g_log) {
    fputs(line, g_log);
    fputc('\n', g_log);
    fflush(g_log);
  }
  consoleUpdate(nullptr);
}

static void Logf(const char* fmt, ...) {
  char line[256];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(line, sizeof(line), fmt, ap);
  va_end(ap);
  fexhz_backend_log(line);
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
  for (unsigned i = 0; i < 60 * 60 * 5; ++i) {
    padUpdate(pad);
    if (padGetButtonsDown(pad) & HidNpadButton_Plus) {
      break;
    }
    consoleUpdate(nullptr);
    svcSleepThread(1000000000ll / 60);
  }
}

static bool KeyLine(const std::string& l) {
  static const char* const keys[] = {"TRACE ", "FEX I TRACE ", "JIT_", "PUBLISH_", "OK ", "DIFF", "PASS", "FAIL", "LOG_WARN", "FATAL", "FEX ASSERT"};
  for (auto* k : keys) {
    if (l.rfind(k, 0) == 0) {
      return true;
    }
  }
  return false;
}

static void PrintSummary(const RunArgs& args, bool ran) {
  const fexhz_publish_stats* s = fexhz_backend_stats();
  consoleClear();
  Logf("FEXHZ_SUMMARY base FEX 957754da (macOS port) + Horizon patch");
  const char* mode = s->mode == 1 ? "ranges" : s->mode == 2 ? "full-fallback" : "none";
  Logf("FEXHZ_PUBLISH mode=%s ranges ok=%u fail=%u rc=0x%08x | full ok=%u fail=%u rc=0x%08x | create ok=%u fail=%u rc=0x%08x", mode,
       s->ranges_ok, s->ranges_fail, s->ranges_fail_rc, s->full_ok, s->full_fail, s->full_fail_rc, s->create_ok, s->create_fail,
       s->create_fail_rc);
  for (const auto& l : g_lines) {
    if (KeyLine(l) && l.rfind("FEXHZ", 0) != 0) {
      printf("%s\n", l.c_str());
    }
  }
  if (ran) {
    Logf("FEXHZ_REGS matched=%d mismatched=%d expected=5 ran_to_hlt=%d rip_after=0x%llx", args.result.matched, args.result.mismatched,
         args.result.ran_to_hlt, (unsigned long long)args.result.rip_after);
  } else {
    Logf("FEXHZ_REGS not reached (thread not created)");
  }
  Logf("FEXHZ_VERDICT %s stage=%d rc=%d", (ran && args.rc == 0) ? "PASS" : "FAIL", args.result.stage, args.rc);
  consoleUpdate(nullptr);
}

int main() {
  PadState pad;
  consoleInit(nullptr);
  padConfigureInput(1, HidNpadStyleSet_NpadStandard);
  padInitializeDefault(&pad);

  // No fsdevMountSdmc(): see the header comment. A failing fopen only costs the log.
  g_log = fopen("sdmc:/fexcore-harness.log", "wb");
  if (!g_log) {
    const int e = errno;
    Logf("LOG_WARN fopen sdmc:/fexcore-harness.log errno=%d (%s); continuing without a log", e, strerror(e));
  }
  Logf("FEXCore mov segments: mov.asm (x86-64, 1 hilo, codigo inmutable)");

  FEXCore::Allocator::SetJITBackend(fexhz_kaihen_backend());

  RunArgs args;
  bool ran = false;
  pthread_attr_t attr;
  pthread_attr_init(&attr);
  pthread_attr_setstacksize(&attr, 4 * 1024 * 1024);
  pthread_t th;
  if (pthread_create(&th, &attr, RunThread, &args) != 0) {
    Logf("FAIL pthread_create (4 MiB stack)");
  } else {
    pthread_join(th, nullptr);
    ran = true;
  }
  pthread_attr_destroy(&attr);

  PrintSummary(args, ran);
  Logf("pulsa + para salir");
  WaitExit(&pad);
  if (g_log) {
    fclose(g_log);
  }
  consoleExit(nullptr);
  return 0;
}
