# Mini guest runners reuse the runtime's arena, trampoline, dispatcher and threads.
ROOT := $(abspath ../..)
CASE ?= fcmp
ifeq ($(filter $(CASE),fcmp atomic atomic-unaligned refcount rendezvous publish publish-relaxed),)
$(error unknown mini CASE)
endif
OUT ?= $(ROOT)/out/minilift/$(CASE)
include $(OUT)/config.mk
SRC := $(ROOT)/runtime/switch/source
BARE := $(ROOT)/runtime/bare
HOST_BIN := $(OUT)/mini-$(CASE)-host
HOST_CC ?= aarch64-linux-gnu-gcc
HOST_FLAGS := -O2 -static -no-pie -march=armv8.5-a -ffunction-sections -fdata-sections -I$(SRC) -DMINI_ENTRY=$(MINI_ENTRY) -DMINI_NAME='"$(MINI_NAME)"'
HOST_SOURCES := $(ROOT)/tests/minilift/mini_adapter.c $(SRC)/lift_guest_arena.c $(SRC)/lift_threads.c $(BARE)/threads.S $(BARE)/trampoline.S $(BARE)/dispatch_guest.S $(OUT)/dispatch_gen.c $(OUT)/code_000.s
ifneq ($(filter $(CASE),rendezvous publish publish-relaxed),)
HOST_FLAGS += -DMINI_SYNC -fshort-wchar
HOST_SOURCES += $(ROOT)/tests/minilift/mini_sync_support.c $(BARE)/guest_call.S $(OUT)/sw_libc_shims.c
endif
ifneq ($(filter $(CASE),publish publish-relaxed),)
HOST_FLAGS += -DMINI_NATIVE -DME1_HOST_BENCH -pthread -I$(BARE) -I$(ROOT)/runtime/host/include -I$(ROOT)/runtime/switch/profiler
HOST_SOURCES += $(ROOT)/tests/minilift/mini_native_support.c $(SRC)/lift_sync.c $(SRC)/lift_2c0.c $(BARE)/guest_context.c $(BARE)/guest_context.S
endif
.PHONY: host run-host
host: $(HOST_BIN)
$(HOST_BIN): $(HOST_SOURCES) Makefile
	$(HOST_CC) $(HOST_FLAGS) -Wl,-Map,$(HOST_BIN).map -Wl,--gc-sections $(HOST_SOURCES) -o $@
run-host: $(HOST_BIN)
	qemu-aarch64-static $(HOST_BIN) $(OUT)/lift/guest_image.bin

$(OUT)/sw_libc_shims.c: $(BARE)/libc_shims.c $(ROOT)/runtime/host/host_libc_patch.sed
	@sed 's/^extern uint8_t guest\[\];/extern uint8_t *guest;/' $< | sed -e '1s/^\xEF\xBB\xBF//' -e '1i #include <stdint.h>' -e '1i #include <string.h>' | awk 'BEGIN { skip = 0 } /^static int64_t sh_call\(uint64_t op, uint64_t \*block\)/ { print "extern int64_t mini_sh_call(uint64_t op, uint64_t *block);"; print "static int64_t sh_call(uint64_t op, uint64_t *block) { return mini_sh_call(op, block); }"; skip = 1; next } skip && /^}/ { skip = 0; next } !skip { print }' | sed -f $(ROOT)/runtime/host/host_libc_patch.sed > $@
