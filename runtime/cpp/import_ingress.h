// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "hle_reentry.h"
namespace lift_cpp {
// Uses the linked production import map and host_shim_hit, including its hooks.
// Link the selected base's existing C implementation; no provider substitution.
struct SyntheticImport { uint64_t pc; const char *name; void (*shim)(); };
// Startup-only metadata, generated from verified guest_modules_synth.s identities.
void bind_synthetic_imports(const SyntheticImport *,size_t);
bool resolve_import(uint64_t pc,Route &route);
uint64_t dispatch_import(Executor &,const Route &,const uint64_t *,LiftHleResult &);
// Both backends can use this capture: return PC comes from guest stack, never
// from args[8], which is the ARM host LR in the historical bridge.
void capture_import(FILE *,const Route &,const LiftHleCall &,const uint8_t *arena,size_t size,bool entering);
}
