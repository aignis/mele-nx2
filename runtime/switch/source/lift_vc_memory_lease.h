/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef LIFT_VC_MEMORY_LEASE_H
#define LIFT_VC_MEMORY_LEASE_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Half-open normalized guest byte interval. Zero is failure, never a lease.
 * Shared by ordinary guest stores and GPU readback transactions. A readback
 * acquires before recording its download and releases after its final copy.
 * Tokens may transfer to a scheduler callback; release exactly once.
 */
uint64_t lift_vc_memory_write_acquire(uint64_t guest_address, uint64_t size);
void lift_vc_memory_write_release(uint64_t token);
#ifdef __cplusplus
}
#endif
#endif
