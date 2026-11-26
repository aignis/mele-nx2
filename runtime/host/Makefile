.SECONDARY:
# AArch64 Linux host bench for the lifted corpus (runs under qemu-aarch64-static).
ROOT := $(abspath ../..)
ARTIFACT_ROOT ?= $(ROOT)
SRC := $(ROOT)/runtime/switch/source
BARE := $(ROOT)/runtime/bare
GEN := $(ARTIFACT_ROOT)/out/lift-gen
PD3 := $(ARTIFACT_ROOT)/out/pd3-gen
IMP := $(ARTIFACT_ROOT)/out/codex-imports/final
CC := aarch64-linux-gnu-gcc
BUILD := build
TARGET := $(BUILD)/lift-host
CORPUS := $(wildcard $(ARTIFACT_ROOT)/out/lift-elf/code_*.o) $(ARTIFACT_ROOT)/out/lift-elf/guest_modules_synth.o
IMAGE ?= $(ARTIFACT_ROOT)/out/lift/guest_image.bin
HOST_ROOT := /mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1

CFLAGS := -pthread -O2 -g -Wall -Wextra -Wno-unused-parameter -fshort-wchar -DME1_HOST_BENCH -I$(BARE) -Iinclude -I$(SRC) -I$(IMP) -I$(PD3)
# The bare benchmark path is built at -O2.  The HLE dispatcher is hot while
# UE3 enumerates localization keys, so retain the same optimization level.
GENCFLAGS := -pthread -I$(BARE) -O2 -g -w -fshort-wchar -DME1_HOST_BENCH -DME1_HOST_ROOT='"$(HOST_ROOT)/"' -I$(SRC) -I$(IMP) -I$(PD3) -I$(GEN)
LDFLAGS := -pthread -static -no-pie -Wl,--no-gc-sections
# The shared .sed patches move the timer to CNTPCT_EL0 for the console (cntvct_el0 kills the
# NRO, decision #30); qemu-user traps CNTPCT_EL0 (SIGILL), so the bench copies read CNTVCT_EL0.
HOST_COUNTER_SED := 's/cntpct_el0/cntvct_el0/g'

# name -> source; compiled with CFLAGS unless listed in GENSRC (generated, warnings off)
OBJS := main lift_sync lift_dispatch lift_videoout lift_equeue lift_pm4_queue lift_dispatch_support lift_cpu_fault lift_placeholders lift_guest_arena lift_hle_platform \
        guest_call guest_context guest_context_asm dispatch_guest sw_trampoline lift_fast_libc bink_yield oodle_hle \
        sw_libc_shims sw_libm_shims sw_heapwatch lift_threads lift_2c0 lift_spin_yield sw_threads_asm sw_gnm_driver filelist_blob \
        shims_gen dispatch_gen imports_gen import_names import_ids objects_gen import_map
VC_MOCK ?= 0
ifeq ($(VC_MOCK),1)
CFLAGS += -DLIFT_VIDEOCORE -DME1_HOST_VC_MOCK
OBJS += lift_videocore_bridge lift_vc_mock vc_dispatch_test vc_dispatch_trampoline
RENDER_STATS := 1
endif
# Linux AArch64 real video_core, linked dynamically against a local sysroot.
VC_LINUX ?= 0
ifeq ($(VC_LINUX)$(VC_MOCK),11)
$(error VC_LINUX and VC_MOCK are mutually exclusive)
endif
ifeq ($(VC_LINUX),1)
CFLAGS += -DLIFT_VIDEOCORE -DME1_HOST_VC_LINUX
OBJS += lift_videocore_bridge vc_dispatch_test vc_dispatch_trampoline
RENDER_STATS := 1
endif
# Use the bounded platform HLE for pad/audio/user service by default.  The inline
# bare pad shim clears 128 bytes although OrbisPadData is 120 bytes.
IO_HLE ?= 1
ifeq ($(IO_HLE),1)
OBJS += lift_hle_io
IO_PATCH := | sed -f host_io_patch.sed
endif
# A/B: default retains the original instantaneous silent port.
HOST_AUDIO_PACED ?= 0
.DEFAULT_GOAL := all
ifeq ($(HOST_AUDIO_PACED),1)
BUILD := build-paced
TARGET := $(BUILD)/lift-host
ifneq ($(IO_HLE),1)
$(error HOST_AUDIO_PACED=1 requires IO_HLE=1)
endif
OBJS += lift_audio_silent
CFLAGS += -DME1_HOST_AUDIO_PACED -pthread -I.
LDFLAGS += -pthread
$(BUILD)/lift_audio_silent.o: lift_audio_silent.c lift_audio_silent.h | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
endif
# OODLE=1: real Oodle (kraken) decompression like the NRO. ooz_glue.cpp is C++ and the WSL cross toolchain has no
# aarch64 g++, so it is compiled with devkitA64's g++ (freestanding flags, no libstdc++ needed) and linked here.
OODLE ?= 0
DKA_CXX ?= /opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++
ifeq ($(OODLE),1)
OBJS += lift_hle_oodle ooz_glue
CFLAGS += -DME1_HOST_REAL_OODLE
$(BUILD)/ooz_glue.o: $(BARE)/ooz/ooz_glue.cpp | $(BUILD)
	$(DKA_CXX) -O2 -std=gnu++14 -fno-exceptions -fno-rtti -fno-threadsafe-statics -fno-strict-aliasing -w -DOOZ_HOST -c $< -o $@
endif
# RENDER_STATS=1: link lift_render_job.c (per-flip RENDER_FLIP draw/dispatch counts with ME1_RENDER_STATS=1).
RENDER_STATS ?= 0
# JOBDUMP=1: also enable opt-in ME1FRAME dumps for selected flips.
JOBDUMP ?= 0
ifneq ($(filter 1,$(RENDER_STATS) $(JOBDUMP)),)
OBJS += lift_render_job
endif
ifeq ($(JOBDUMP),1)
CFLAGS += -DME1_JOBDUMP
endif
# HEAP=1: link lift_heap.c (HEAP_STAT diagnostics with ME1_HEAP_STATS=1).
HEAP ?= 0
ifeq ($(HEAP),1)
OBJS += lift_heap lift_heap_core
endif
# T257=1: first-touch page census of the guest arena (runtime/host/t257_page_census.c, T257_DIR=...).
# read()/write() are wrapped so kernel accesses to the arena are replayed in user space; memset avoids
# DC ZVA on protected pages (QEMU 8.2 faults internally).  Run with qemu -cpu neoverse-n2 (no FEAT_MOPS).
T257 ?= 0
ifeq ($(T257),1)
OBJS += t257_page_census
CFLAGS += -DLIFT_T257_PAGES
LDFLAGS += -Wl,--wrap=read,--wrap=write,--wrap=memset -Wl,-Map=$(TARGET).map
endif
$(BUILD)/t257_page_census.o: t257_page_census.c t257_page_census.h | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
# EXTRA_CFLAGS: e.g. -DHOST_STACK_SIZE=1048576 -DLIFT_STACK_PROBE
CFLAGS += $(EXTRA_CFLAGS)
# Diagnostic hooks must also reach generated libc_shims (GENCFLAGS).
GENCFLAGS += $(filter -DLIFT_WAIT_GRAPH% -DLIFT_SYNC_CHECKS%,$(EXTRA_CFLAGS))
T1_PROGRESS ?= 0
ifeq ($(T1_PROGRESS),1)
CFLAGS += -DLIFT_INDIRECT_DIAGNOSTIC
OBJS += t1_progress
LDFLAGS += -Wl,--wrap=me1_diag_block
endif
OFILES := $(addprefix $(BUILD)/,$(addsuffix .o,$(OBJS)))

.PHONY: all clean run
all: $(TARGET)

$(BUILD):
	@mkdir -p $@

$(BUILD)/t1_progress.o: t1_progress.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/lift_spin_yield.o: $(SRC)/lift_spin_yield.S | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/main.o: main.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/vc_dispatch_test.o: vc_dispatch_test.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/vc_dispatch_trampoline.o: vc_dispatch_trampoline.S | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

# Host-only dynamic diagnostics.  Keep the Switch source untouched: compile a
# generated copy with a final fibre-table dump used by the QEMU probe.
$(BUILD)/lift_threads.c: $(SRC)/lift_threads.c Makefile
	@awk '1; END { print ""; print "extern const char *lift_last_shim;"; print "static const char *host_thread_state(int s) { return s == TH_RUNNABLE ? \"RUNNABLE\" : s == TH_RUNNING ? \"RUNNING\" : s == TH_DONE ? \"DONE\" : \"FREE\"; }"; print "void me1_host_dump_threads(uint64_t flag, unsigned reads, unsigned changes) {"; print "    printf(\"HOST_FLAG_FINAL value=0x%08llx reads=%u changes=%u current_slot=%d last_hle=%s\\n\", (unsigned long long)flag, reads, changes, g_current_idx, lift_last_shim ? lift_last_shim : \"-\");"; print "    printf(\"HOST_THREAD_STATE main= %s fn=0x80 hle=see_wait_trace\\n\", host_thread_state(g_main_state));"; print "    for (int i = 0; i < THREAD_MAX; i++) if (g_threads[i].state != TH_FREE) printf(\"HOST_THREAD_STATE slot=%d state=%s fn=0x%llx sp=0x%llx hle=%s current=%d\\n\", i, host_thread_state(g_threads[i].state), (unsigned long long)g_threads[i].guest_fn, (unsigned long long)g_threads[i].guest_sp, i == g_current_idx && lift_last_shim ? lift_last_shim : \"not-in-HLE\", i == g_current_idx);"; print "    fflush(stdout);"; print "}"; }' $< > $@

$(BUILD)/lift_%.o: $(BUILD)/lift_%.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
# Mixed 64-bit release / contained 32-bit acquire guest labels.
$(BUILD)/lift_pm4_queue.o: $(SRC)/lift_pm4_queue.c $(BARE)/label_access.h Makefile | $(BUILD)
	$(CC) $(CFLAGS) -fno-strict-aliasing -c $< -o $@
# Platform sources compiled straight from runtime/switch/source (lift_dispatch, lift_videoout, ...).
$(BUILD)/lift_%.o: $(SRC)/lift_%.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/lift_dispatch_support.o: $(SRC)/lift_dispatch_support.S | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/guest_context.o: $(BARE)/guest_context.c $(BARE)/guest_context.h $(BARE)/guest_context_abi.h | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/guest_context_asm.o: $(BARE)/guest_context.S $(BARE)/guest_context_abi.h | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/guest_call.o: $(BARE)/guest_call.S | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/bink_yield.o: $(BARE)/bink_yield.S | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/oodle_hle.o: $(BARE)/oodle_hle.S | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
# Bare asm copies: incomplete CPU helpers terminate; PAUSE has its own hint helper.
$(BUILD)/sw_dispatch_guest.S: $(BARE)/dispatch_guest.S $(BARE)/guest_context_asm.h Makefile | $(BUILD)
	@sed -e '1s/^\xEF\xBB\xBF//' -e 's/\r$$//' $< | awk '{ print; if ($$0 == "    bl   me1_diag_block") print "    ldr  x0, [sp, #16]" }' > $@
$(BUILD)/dispatch_guest.o: $(BUILD)/sw_dispatch_guest.S
	$(CC) $(CFLAGS) -DLIFT_INDIRECT_CACHE -c $< -o $@
$(BUILD)/sw_trampoline.S: $(BARE)/trampoline.S $(BARE)/guest_context_asm.h $(ROOT)/scripts/gen_fast_trampoline.py Makefile | $(BUILD)
	@sed -e '1s/^\xEF\xBB\xBF//' -e 's/\r$$//' -e '/^    RECOMP_STUB _recomp_spin_pause$$/d' -e '/^    RECOMP_STUB _recomp_unsupported_instruction$$/d' -e '/^\\name:/{n;s/.*/    adr x16, 9f\n    b lift_stub_common\n9: .asciz "\\name"/}' $< | python3 $(ROOT)/scripts/gen_fast_trampoline.py > $@
$(BUILD)/sw_trampoline.o: $(BUILD)/sw_trampoline.S
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/sw_threads_asm.S: $(BARE)/threads.S | $(BUILD)
	@sed -e '1s/^﻿//' -e 's/$$//' $< > $@
$(BUILD)/sw_threads_asm.o: $(BUILD)/sw_threads_asm.S
	$(CC) $(CFLAGS) -c $< -o $@
# gnm driver: guest pointer + semihosting `sh` replaced by the platform's (see lift_hle_platform.c)
$(BUILD)/sw_gnm_driver.c: $(BARE)/gnm/gnm_driver.c host_timer_patch.sed $(SRC)/lift_pm4_queue.h $(ROOT)/scripts/patch_pm4_driver.py Makefile | $(BUILD)
	@sed -e 's/^extern uint8_t guest\[\];/extern uint8_t *guest;/' -e 's/^static int64_t sh(uint64_t op, void \*blk);/int64_t sh(uint64_t op, void *blk);/' -e 's/^static int64_t sh(uint64_t op, void \*blk) {/static int64_t sh_unused(uint64_t op, void *blk) {/' $< | sed -f host_timer_patch.sed | sed -e $(HOST_COUNTER_SED) -e 's/if (ca \&\& cs) process_locked(ca, cs \/ 4, 0);/if (ca \&\& cs) lift_pm4_enqueue(ca, cs \/ 4);/' -e 's/if (da \&\& ds) process_locked(da, ds \/ 4, 0);/if (da \&\& ds) lift_pm4_enqueue(da, ds \/ 4);/' -e '1i #include "lift_pm4_queue.h"' | python3 $(ROOT)/scripts/patch_pm4_driver.py > $@
	@printf "\nvoid lift_pm4_execute_packet(uint64_t addr, uint64_t dwords) { process(addr, dwords, 0); }\n" >> $@
$(BUILD)/sw_gnm_driver.o: $(BUILD)/sw_gnm_driver.c $(BARE)/label_access.h Makefile
	$(CC) $(GENCFLAGS) -fno-strict-aliasing -I$(BARE)/gnm -c $< -o $@
$(BUILD)/sw_libc_shims.c: $(BARE)/libc_shims.c Makefile host_libc_patch.sed host_io_patch.sed | $(BUILD)
	@sed 's/^extern uint8_t guest\[\];/extern uint8_t *guest;/' $< | awk '\
		BEGIN { host = 0 } \
		/^static int64_t sh_call\(uint64_t op, uint64_t \*block\)/ { \
			print "static int64_t sh_call(uint64_t op, uint64_t *block) {"; \
			print "#ifdef ME1_HOST_BENCH"; \
			print "    return host_sh_call(op, block);"; \
			print "#else"; host = 1; next \
		} \
		host && /^}/ { print "#endif"; print; host = 0; next } \
		!host { print }' | sed -f host_libc_patch.sed $(IO_PATCH) | sed -e $(HOST_COUNTER_SED) > $@
$(BUILD)/filelist.txt: | $(BUILD)
	python3 $(ROOT)/tools/gen_filelist.py $(HOST_ROOT) $@
$(BUILD)/filelist_blob.o: filelist_blob.S $(BUILD)/filelist.txt | $(BUILD)
	$(CC) $(CFLAGS) -DFILELIST_PATH=\"$(BUILD)/filelist.txt\" -c $< -o $@
$(BUILD)/sw_%.c: $(BARE)/%.c | $(BUILD)
	@sed 's/^extern uint8_t guest\[\];/extern uint8_t *guest;/' $< | awk '\
		BEGIN { host = 0 } \
		/^static int64_t sh_call\(uint64_t op, uint64_t \*block\)/ { \
			print "static int64_t sh_call(uint64_t op, uint64_t *block) {"; \
			print "#ifdef ME1_HOST_BENCH"; \
			print "    return host_sh_call(op, block);"; \
			print "#else"; host = 1; next \
		} \
		host && /^}/ { print "#endif"; print; host = 0; next } \
		!host { print }' > $@
$(BUILD)/sw_%.o: $(BUILD)/sw_%.c
	$(CC) $(GENCFLAGS) -c $< -o $@
$(BUILD)/shims_gen.o: $(GEN)/shims_gen.c | $(BUILD)
	$(CC) $(GENCFLAGS) -c $< -o $@
$(BUILD)/dispatch_gen.o: $(GEN)/dispatch_gen.c $(ROOT)/scripts/patch_dispatch_counter.py | $(BUILD)
	python3 $(ROOT)/scripts/patch_dispatch_counter.py < $< > $(BUILD)/dispatch_gen_patched.c
	$(CC) $(GENCFLAGS) -c $(BUILD)/dispatch_gen_patched.c -o $@
$(BUILD)/%.o: $(PD3)/%.c | $(BUILD)
	$(CC) $(GENCFLAGS) -c $< -o $@
$(BUILD)/import_map.o: $(IMP)/import_map.c | $(BUILD)
	$(CC) $(GENCFLAGS) -c $< -o $@

.PHONY: cpu-abi-check
cpu-abi-check: $(CORPUS) $(BUILD)/guest_context.o
	@python3 $(ROOT)/scripts/cpu_abi.py --runtime $(BUILD)/guest_context.o --objects $(CORPUS)

$(TARGET): $(OFILES) $(CORPUS) $(VC_OBJECTS) | cpu-abi-check
	@echo LINK $@
	@$(CC) $(LDFLAGS) -o $@ $(sort $(OFILES)) $(VC_OBJECTS) -Wl,--start-group -lgcc -lgcc_eh -lc -Wl,--end-group $(CORPUS) $(VC_LIBS)

run: $(TARGET)
	qemu-aarch64-static -L /usr/aarch64-linux-gnu -E ME1_GUEST_IMAGE=$(IMAGE) $(TARGET)

clean:
	rm -rf $(BUILD)

$(addprefix $(BUILD)/,lift_heap.o lift_equeue.o lift_videoout.o lift_render_job.o lift_pm4_queue.o lift_sync.o lift_videocore_bridge.o lift_hle_io.o): $(SRC)/lift_sync.h $(SRC)/lift_service_owner.h

$(BUILD)/sw_libc_shims.o: $(BARE)/hle_service_locks.h $(SRC)/lift_sync.h $(SRC)/lift_service_owner.h
$(BUILD)/lift_threads.o: $(SRC)/lift_sync.h $(SRC)/lift_service_owner.h

$(BUILD)/lift_threads.o $(BUILD)/lift_spin_yield.o: $(SRC)/lift_thread_state.h

$(BUILD)/sw_gnm_driver.o: $(BARE)/hle_service_locks.h $(SRC)/lift_sync.h $(SRC)/lift_service_owner.h
