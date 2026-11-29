#pragma once
#include <stdint.h>
extern "C" void t1134_platform_init();
extern "C" uint64_t t1134_affinity();
extern "C" unsigned t1134_cpu();
extern "C" long t1134_freq(unsigned);
extern "C" const unsigned t1134_rcpc;
extern "C" unsigned long t1134_hwcap;
