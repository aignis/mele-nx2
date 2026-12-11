// SPDX-License-Identifier: GPL-2.0-or-later
#include "va_range.h"
#include <cassert>
int main(){assert(outside(0,0xfe000000));assert(!outside(0xfe000000,1));assert(!outside(0xfdffffff,2));assert(!outside(0xffffffff,1));assert(outside(0x100000000,1));assert(!outside(UINT64_MAX,2));assert(!outside(1,0));}
