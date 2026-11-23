#pragma once
#include <cstddef>
extern "C" void t8b_diag_init();
extern "C" void t8b_diag_mark(const char*);
extern "C" void t8b_diag_printf(const char*,...);
extern "C" int lift_log_fd();
extern "C" void t8b_diag_stack(const char*);
