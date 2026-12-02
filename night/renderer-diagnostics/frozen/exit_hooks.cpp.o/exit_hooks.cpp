// SPDX-License-Identifier: GPL-2.0-or-later
#include "blackbox116.h"
// Link with --wrap for each symbol below. No signal handlers or GPU operations.
extern "C" {
[[noreturn]] void __real_abort();
void __real__Z16assert_fail_implv();
[[noreturn]] void __real__Z16unreachable_implv();
[[noreturn]] void __real___assert_func(const char*,int,const char*,const char*);
[[noreturn]] void __wrap_abort() {
 Blackbox116::Dump("abort"); __real_abort();
}
void __wrap__Z16assert_fail_implv() {
 Blackbox116::Dump("assertion"); __real__Z16assert_fail_implv();
}
[[noreturn]] void __wrap__Z16unreachable_implv() {
 Blackbox116::Dump("unreachable"); __real__Z16unreachable_implv();
}
[[noreturn]] void __wrap___assert_func(const char* file,int line,const char* fn,const char* expr) {
 Blackbox116::Dump("assertion_libc"); __real___assert_func(file,line,fn,expr);
}
}
