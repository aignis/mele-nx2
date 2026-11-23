# Switch 2 alignment probe; the instruction sequences are assembled by LLVM clang.
.SUFFIXES:
ifeq ($(strip $(DEVKITPRO)),)
$(error Please set DEVKITPRO)
endif
TARGET := me1-audio-probe
BUILD := build-me1-audio-probe
APP_TITLE := me1-sw2 audio output probe
APP_AUTHOR := me1-sw2
APP_VERSION := 1.0
include $(DEVKITPRO)/libounce/switch2_rules
ARCH := $(SWITCH2_CPU) -mtp=soft -fPIE
CFLAGS := -g -Wall -Wextra -O2 -ffunction-sections $(ARCH) $(INCLUDE) -D__SWITCH__
LDFLAGS = -specs=$(LIBNX)/switch.specs -g $(ARCH) -Wl,-Map,$(TARGET).map
LIBS := -lnx -lm
LIBDIRS := $(PORTLIBS) $(LIBNX)
ifneq ($(BUILD),$(notdir $(CURDIR)))
export OUTPUT := $(CURDIR)/$(TARGET)
export TOPDIR := $(CURDIR)
export VPATH := $(CURDIR)/source
export DEPSDIR := $(CURDIR)/$(BUILD)
export OFILES := main.o
export CFLAGS := $(CFLAGS)
export LDFLAGS := $(LDFLAGS)
export LIBS := $(LIBS)
export INCLUDE := $(foreach dir,$(LIBDIRS),-I$(dir)/include) -I$(CURDIR)/$(BUILD)
export LIBPATHS := $(foreach dir,$(LIBDIRS),-L$(dir)/lib)
export NROFLAGS += --nacp=$(CURDIR)/$(TARGET).nacp
.PHONY: all $(BUILD) dist
all: $(BUILD) dist
$(BUILD):
	@[ -d $@ ] || mkdir -p $@
	@$(MAKE) --no-print-directory -C $@ -f $(CURDIR)/Makefile
dist: $(BUILD)
	@mkdir -p ../../dist
	@cp $(TARGET).nro ../../dist/$(TARGET).nro
else
TOPDIR := $(abspath $(CURDIR)/..)
OUTPUT := $(TOPDIR)/$(TARGET)
VPATH := $(TOPDIR)/source
OFILES := main.o
INCLUDE := -I$(DEVKITPRO)/libounce/include -I$(DEVKITPRO)/libnx/include -I$(PORTLIBS)/include
LIBPATHS := -L$(DEVKITPRO)/libounce/lib -L$(DEVKITPRO)/libnx/lib -L$(PORTLIBS)/lib
LIBS := -lnx -lm
CC := $(DEVKITPRO)/devkitA64/bin/aarch64-none-elf-gcc
LD := $(CC)
CFLAGS += $(INCLUDE)
include $(DEVKITPRO)/libounce/switch2_rules
.PHONY: all
all: $(OUTPUT).nro
$(OUTPUT).nro: $(OUTPUT).elf $(OUTPUT).nacp
$(OUTPUT).elf: $(OFILES)
-include $(OFILES:.o=.d)
endif
