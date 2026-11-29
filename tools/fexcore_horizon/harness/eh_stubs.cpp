// SPDX-License-Identifier: MIT
// FEXCore is built -fno-exceptions, so no C++ exception can legitimately be thrown or caught in this program. The
// libstdc++ objects it links still contain throw paths (std::__throw_*), which would pull in libgcc's unwinder. That
// unwinder reads GCSPR_EL0 / TPIDR2_EL0 (guarded by runtime feature checks), and scripts/check_nro.py rejects those
// system registers in an NRO. These definitions cut the unwinder out; reaching any of them is a fatal error.
#include <cstdio>
#include <cstdlib>

extern "C" {
[[noreturn]] static void FatalEH(const char* What) {
  fprintf(stderr, "FATAL: C++ exception machinery reached (%s); FEXCore for Horizon is built without exceptions\n", What);
  abort();
}

void* __cxa_allocate_exception(size_t) {
  FatalEH("__cxa_allocate_exception");
}
void __cxa_free_exception(void*) {
  FatalEH("__cxa_free_exception");
}
void __cxa_throw(void*, void*, void (*)(void*)) {
  FatalEH("__cxa_throw");
}
void __cxa_rethrow() {
  FatalEH("__cxa_rethrow");
}
void* __cxa_begin_catch(void*) {
  FatalEH("__cxa_begin_catch");
}
void __cxa_end_catch() {
  FatalEH("__cxa_end_catch");
}
void _Unwind_Resume(void*) {
  FatalEH("_Unwind_Resume");
}
int __gxx_personality_v0(int, int, unsigned long long, void*, void*) {
  FatalEH("__gxx_personality_v0");
}
// Referenced by libstdc++ iostream/locale objects; each would otherwise pull eh_catch.o / eh_personality.o and with
// them libgcc's unwinder.
void __cxa_call_unexpected(void*) {
  FatalEH("__cxa_call_unexpected");
}
bool fexhz_uncaught_exception() __asm__("_ZSt18uncaught_exceptionv");
bool fexhz_uncaught_exception() {
  return false;
}
int fexhz_uncaught_exceptions() __asm__("_ZSt19uncaught_exceptionsv");
int fexhz_uncaught_exceptions() {
  return 0;
}
}
