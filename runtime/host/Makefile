ROOT := $(abspath ../..)
CC := aarch64-linux-gnu-gcc
BUILD := build
TARGET := $(BUILD)/lift-host
CORPUS := $(wildcard $(ROOT)/out/lift-elf/code_*.o)
SHIMS := $(ROOT)/out/lift-gen/shims_gen.c
SUPPORT := $(ROOT)/runtime/switch/source/runtime_lift_support.S
PLACEHOLDER := $(ROOT)/runtime/switch/source/lift_placeholders.c
ARENA := $(ROOT)/runtime/switch/source/lift_guest_arena.c
PLATFORM := $(ROOT)/runtime/switch/source/lift_hle_platform.c
GUESTCALL := $(ROOT)/runtime/bare/guest_call.S
IMAGE ?= $(ROOT)/out/lift/guest_image.bin
BINK := $(ROOT)/runtime/bare/bink_yield.S
OODLE := $(ROOT)/runtime/bare/oodle_hle.S

CFLAGS := -O2 -g -Wall -Wextra -Iinclude -I$(ROOT)/runtime/switch/source
LDFLAGS := -static -no-pie -Wl,--no-gc-sections

.PHONY: all clean run
all: $(TARGET)

$(BUILD):
	@mkdir -p $@

$(BUILD)/main.o: main.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/shims_gen.o: $(SHIMS) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/lift_placeholders.o: $(PLACEHOLDER) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/runtime_lift_support.o: $(SUPPORT) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/lift_guest_arena.o: $(ARENA) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/lift_hle_platform.o: $(PLATFORM) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/guest_call.o: $(GUESTCALL) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/bink_yield.o: $(BINK) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/oodle_hle.o: $(OODLE) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(TARGET): $(BUILD)/main.o $(BUILD)/shims_gen.o $(BUILD)/lift_placeholders.o $(BUILD)/runtime_lift_support.o $(BUILD)/bink_yield.o $(BUILD)/oodle_hle.o $(BUILD)/lift_guest_arena.o $(BUILD)/lift_hle_platform.o $(BUILD)/guest_call.o $(CORPUS)
	@echo LINK $@
	@$(CC) $(LDFLAGS) -o $@ $^

run: $(TARGET)
	qemu-aarch64-static -L /usr/aarch64-linux-gnu -E ME1_GUEST_IMAGE=$(IMAGE) $(TARGET)

clean:
	rm -rf $(BUILD)
