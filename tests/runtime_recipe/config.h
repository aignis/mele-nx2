/* Rebuilt77b/80b: uniform runtime configuration matching70. */
#ifndef LIFT_RUNTIME_RECIPE_CONFIG_H
#define LIFT_RUNTIME_RECIPE_CONFIG_H
#if !defined(LIFT_T73_SIX_CORE) || !defined(LIFT_NATIVE_2CORE) || !defined(LIFT_SYNC_CHECKS) || !defined(ME1_AUDIO) || !defined(LIFT_CONTEXT_ASSERT)
#error incompatible runtime recipe: six-core/native/audio/context required
#endif
#if !defined(LIFT_RECIPE_HEAP) || LIFT_RECIPE_HEAP != 1
#error incompatible runtime recipe: HEAP=1 required
#endif
#if !defined(ME1_FAST_HLE) || ME1_FAST_HLE != 0
#error incompatible runtime recipe: fast HLE must be off
#endif
#ifdef __ASSEMBLER__
.pushsection .rodata.lift_recipe,"a"
.asciz "ME1RUNTIME_B:HEAP1:SIX_CORE1:FAST_HLE0:ABI3"
.popsection
#else
static const char lift_runtime_recipe_stamp[] __attribute__((used,section(".rodata.lift_recipe"))) = "ME1RUNTIME_B:HEAP1:SIX_CORE1:FAST_HLE0:ABI3";
#endif
#endif
