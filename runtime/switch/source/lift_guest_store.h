/* SPDX-License-Identifier: MIT */
#ifndef LIFT_GUEST_STORE_H
#define LIFT_GUEST_STORE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
uint64_t lift_guest_store_acquire(uint64_t address,uint64_t bytes);
void lift_guest_store_release(uint64_t token);
#ifdef __cplusplus
}
#endif
#endif
