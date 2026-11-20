# Mini guest runners reuse the runtime's arena, trampoline, dispatcher and threads.
ROOT := $(abspath ../..)
CASE ?= fcmp
ifeq ($(filter $(CASE),fcmp atomic atomic-unaligned),)
$(error CASE must be fcmp, atomic or atomic-unaligned)
endif
OUT := $(ROOT)/out/minilift/$(CASE)
include $(OUT)/config.mk
SRC := $(ROOT)/runtime/switch/source
BARE := $(ROOT)/runtime/bare
HOST_BIN := $(OUT)/mini-$(CASE)-host
HOST_CC ?= aarch64-linux-gnu-gcc
HOST_FLAGS := -O2 -static -no-pie -march=armv8.5-a -ffunction-sections -fdata-sections -I$(SRC) -DMINI_ENTRY=$(MINI_ENTRY) -DMINI_NAME='"$(MINI_NAME)"'
HOST_SOURCES := $(ROOT)/tests/minilift/mini_adapter.c $(SRC)/lift_guest_arena.c $(SRC)/lift_threads.c $(BARE)/threads.S $(BARE)/trampoline.S $(BARE)/dispatch_guest.S $(OUT)/dispatch_gen.c $(OUT)/code_000.s
.PHONY: host run-host
host: $(HOST_BIN)
$(HOST_BIN): $(HOST_SOURCES)
	$(HOST_CC) $(HOST_FLAGS) -Wl,--gc-sections $(HOST_SOURCES) -o $@
run-host: $(HOST_BIN)
	qemu-aarch64-static $(HOST_BIN) $(OUT)/lift/guest_image.bin
