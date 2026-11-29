// SPDX-License-Identifier: MIT
// Host regression for the mov.asm run: the same FEXCore ARM64 JIT that the Horizon harness uses, executed by FEX's vixl
// simulator on an x86-64 Linux host (see sim_regression.sh). It follows fexhz_harness.cpp step by step (context, exit on
// HLT, InitSegments, ExecuteThread, the five mov.asm registers) and shares mov_config.h / mov_segments.h with it, so the
// configuration order that is tested is the one the harness executes.
//
//   sim_mov                run with MovHarness::ConfigureCore()           -> must PASS
//   sim_mov legacy         run with the T1057 order (Set, then Reload)    -> must FAIL with R15 = 0
//   sim_mov [legacy] dis   additionally print the emitted ARM64 code of the block
#include "mov_config.h"
#include "mov_segments.h"

#include <FEXCore/Config/Config.h>
#include <FEXCore/Core/Context.h>
#include <FEXCore/Core/CoreState.h>
#include <FEXCore/Core/HostFeatures.h>
#include <FEXCore/Core/SignalDelegator.h>
#include <FEXCore/Core/X86Enums.h>
#include <FEXCore/Debug/InternalThreadState.h>
#include <FEXCore/HLE/SyscallHandler.h>
#include <FEXCore/Utils/LogManager.h>
#include <FEXCore/fextl/memory.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sys/mman.h>

#include "mov_blob.inc"

namespace {
void MsgHandler(LogMan::DebugLevels Level, const char* Message) {
  fprintf(stderr, "FEX %s %s\n", LogMan::DebugLevelStr(Level), Message);
}
void AssertHandler(const char* Message) {
  fprintf(stderr, "FEX ASSERT %s\n", Message);
}

class NullSignalDelegator final : public FEXCore::SignalDelegator {};
class MinimalSyscallHandler final : public FEXCore::HLE::SyscallHandler {
public:
  MinimalSyscallHandler(uint64_t B, uint64_t S)
    : CodeBase {B}
    , CodeSize {S} {}
  void HandleSyscall(FEXCore::Core::CpuStateFrame*) override {
    ++SyscallsSeen;
  }
  FEXCore::HLE::ExecutableRangeInfo QueryGuestExecutableRange(FEXCore::Core::InternalThreadState*, uint64_t) override {
    return {CodeBase, CodeSize, false};
  }
  std::optional<FEXCore::ExecutableFileSectionInfo> LookupExecutableFileSection(FEXCore::Core::InternalThreadState*, uint64_t) override {
    return std::nullopt;
  }
  unsigned SyscallsSeen {};

private:
  uint64_t CodeBase, CodeSize;
};

// Same features as the harness (Cortex-A78C), host type Linux for the simulator.
FEXCore::HostFeatures MakeHostFeatures() {
  FEXCore::HostFeatures F {};
  F.DCacheLineLog2 = 4;
  F.SupportsAES = 1;
  F.SupportsCRC = 1;
  F.SupportsSHA = 1;
  F.SupportsPMULL_128Bit = 1;
  F.SupportsAtomics = 1;
  F.SupportsDotProd = 1;
  F.HostType = FEXCore::HostFeatures::HostTypeEnum::Linux;
  F.CPUMIDRs.push_back(0x410FD4B0);
  F.ProcessPID = 1;
  return F;
}

struct RegExpect {
  FEXCore::X86State::X86Reg Reg;
  uint64_t Value;
};
// From unittests/ASM/mov.asm "RegData" (identical to fexhz_harness.cpp).
constexpr RegExpect kMovExpect[] = {
  {FEXCore::X86State::REG_RAX, 0xFFFFFFFFFFFFFFFFull}, {FEXCore::X86State::REG_RBX, 0xFFFFFFFFFFFFFFFFull},
  {FEXCore::X86State::REG_RCX, 0xFFFFFFFFFFFFFFFFull}, {FEXCore::X86State::REG_RDX, 0xDEADBEEFBAD0DAD1ull},
  {FEXCore::X86State::REG_R15, 0xDEADBEEFBAD0DAD1ull},
};
} // namespace

int main(int argc, char** argv) {
  bool Legacy = false, Dis = false;
  for (int i = 1; i < argc; ++i) {
    Legacy |= !strcmp(argv[i], "legacy");
    Dis |= !strcmp(argv[i], "dis");
  }
  constexpr uint64_t kWindow = 0x400000, kCode = 0x10000, kStack = 0x300000;
  LogMan::Throw::InstallHandler(AssertHandler);
  LogMan::Msg::InstallHandler(MsgHandler);
  // The simulator runs on a Linux host: guest address g is host address g (no GuestBase).
  void* W = mmap(reinterpret_cast<void*>(kCode), kWindow - kCode, PROT_READ | PROT_WRITE | PROT_EXEC,
                 MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
  if (W != reinterpret_cast<void*>(kCode)) {
    perror("mmap guest window");
    return 1;
  }
  memcpy(reinterpret_cast<void*>(kCode), kMovCode, sizeof(kMovCode));

  if (Legacy) {
    // T1057 order, kept only to prove the regression is detected.
    FEXCore::Config::Initialize();
    FEXCore::Config::Load();
    FEXCore::Config::Set(FEXCore::Config::CONFIG_IS64BIT_MODE, "1");
    FEXCore::Config::Set(FEXCore::Config::CONFIG_SMCCHECKS, "none");
    FEXCore::Config::ReloadMetaLayer();
  } else {
    MovHarness::ConfigureCore();
  }
  // Simulator-only: let the JIT use vixl indirect runtime calls (as TestHarnessRunner does). Set after the reload.
  FEXCore::Config::Set(FEXCore::Config::CONFIG_DISABLE_VIXL_INDIRECT_RUNTIME_CALLS, "0");
  if (Dis) {
    FEXCore::Config::Set(FEXCore::Config::CONFIG_DISASSEMBLE, "2"); // blocks
  }
  const bool CoreOk = MovHarness::ValidCore();
  printf("CFG order=%s is64=%d smc=%d valid=%d\n", Legacy ? "legacy" : "ConfigureCore", int(FEXCore::Config::Get_IS64BIT_MODE()()),
         int(FEXCore::Config::Get_SMCCHECKS()()), int(CoreOk));
  if (!Legacy && !CoreOk) {
    printf("FAIL core config\n");
    return 1;
  }

  auto CTX = FEXCore::Context::Context::CreateNewContext(MakeHostFeatures());
  NullSignalDelegator Signals;
  MinimalSyscallHandler Syscalls(kCode & ~uint64_t {0xFFF}, 0x1000);
  CTX->SetSignalDelegator(&Signals);
  CTX->SetSyscallHandler(&Syscalls);
  CTX->EnableExitOnHLT();
  if (!CTX->InitCore()) {
    printf("FAIL InitCore\n");
    return 2;
  }

  FEXCore::Core::CPUState Initial {};
  Initial.rip = kCode;
  Initial.gregs[FEXCore::X86State::REG_RSP] = kStack;
  auto* Thread = CTX->CreateThread(&Initial);
  auto& Live = Thread->CurrentFrame->State;
  MovHarness::InitSegments(Live);
  if (!MovHarness::ValidSegments(Live)) {
    printf("FAIL segments\n");
    return 3;
  }
  fflush(stdout);
  CTX->ExecuteThread(Thread);
  const auto& S = Thread->CurrentFrame->State;
  const bool RanToHlt = S.rip == kCode + sizeof(kMovCode) - 1;
  printf("rip_after=0x%llx ran_to_hlt=%d syscalls=%u\n", (unsigned long long)S.rip, int(RanToHlt), Syscalls.SyscallsSeen);
  int Matched = 0, Mismatched = 0;
  for (const auto& E : kMovExpect) {
    const uint64_t Got = S.gregs[E.Reg];
    if (Got == E.Value) {
      ++Matched;
      printf("OK   gpr%u = 0x%016llx\n", (unsigned)E.Reg, (unsigned long long)Got);
    } else {
      ++Mismatched;
      printf("DIFF gpr%u got 0x%016llx expected 0x%016llx\n", (unsigned)E.Reg, (unsigned long long)Got, (unsigned long long)E.Value);
    }
  }
  const bool Pass = RanToHlt && Mismatched == 0 && Matched == int(sizeof(kMovExpect) / sizeof(kMovExpect[0])) && Syscalls.SyscallsSeen == 0;
  printf("%s mov.asm: matched=%d mismatched=%d\n", Pass ? "PASS" : "FAIL", Matched, Mismatched);
  return Pass ? 0 : 4;
}
