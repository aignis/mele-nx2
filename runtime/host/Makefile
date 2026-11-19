ROOT := $(abspath ../..)
CC := aarch64-linux-gnu-gcc
BUILD := build
TARGET := $(BUILD)/lift-host
CORPUS := $(wildcard $(ROOT)/out/lift-elf/code_*.o)
SHIMS := $(ROOT)/out/lift-gen/shims_gen.c
SUPPORT := $(ROOT)/runtime/switch/source/runtime_lift_support.S
PLACEHOLDER := $(ROOT)/runtime/switch/source/lift_placeholders.c
BINK := $(ROOT)/runtime/bare/bink_yield.S
OODLE := $(ROOT)/runtime/bare/oodle_hle.S

CFLAGS := -O2 -g -Wall -Wextra -Iinclude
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

$(BUILD)/bink_yield.o: $(BINK) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/oodle_hle.o: $(OODLE) | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(TARGET): $(BUILD)/main.o $(BUILD)/shims_gen.o $(BUILD)/lift_placeholders.o $(BUILD)/runtime_lift_support.o $(BUILD)/bink_yield.o $(BUILD)/oodle_hle.o $(CORPUS)
	$(CC) $(LDFLAGS) -o $@ $^

run: $(TARGET)
	qemu-aarch64-static -L /usr/aarch64-linux-gnu $(TARGET)

clean:
	rm -rf $(BUILD)
