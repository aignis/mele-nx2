// SPDX-License-Identifier: GPL-3.0-or-later
#include "t8_hud_measurements.h"
#include <cassert>
int main() { auto s=T8::HudMeasurements::Read(); assert(s.valid==0 && s.frames==0); }
