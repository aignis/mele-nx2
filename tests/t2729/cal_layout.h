/* SYNTHETIC test layout/hash only. Never use in a device build. */
#include "lift_calibration.h"
static const LiftCalLayout cal_layout={.image_size=128,.arena_size=1024};
static const struct { uint64_t pc;unsigned n;unsigned char bytes[24]; } cal_anchors[]={{1,1,{0}}};
