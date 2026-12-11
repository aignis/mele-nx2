// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
inline bool outside(uint64_t a,uint64_t n){return n && a<=UINT64_MAX-n && (a+n<=0xfe000000ull||a>=0x100000000ull);}
