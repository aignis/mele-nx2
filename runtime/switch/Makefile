TARGET := runtime-io
BUILD := build
SOURCES := source

APP_TITLE := me1-sw2 runtime-io
APP_AUTHOR := me1-sw2
APP_VERSION := 1.0
INCLUDES := ../../vfs

include $(DEVKITPRO)/libounce/switch2_rules

ARCH := $(SWITCH2_CPU) -mtp=soft -fPIE
CFLAGS := -g -Wall -Wextra -O2 -ffunction-sections $(ARCH) $(DEFINES)
CFLAGS += $(INCLUDE) -D__SWITCH__
LDFLAGS = -specs=$(LIBNX)/switch.specs -g $(ARCH) -Wl,-Map,$(TARGET).map
LIBS := -lkaihen -lnx
LIBDIRS := $(PORTLIBS) $(LIBNX)

ifneq ($(BUILD),$(notdir $(CURDIR)))
export OUTPUT := $(CURDIR)/$(TARGET)
export TOPDIR := $(CURDIR)
export VPATH := $(CURDIR)/source $(CURDIR)/../vfs
export DEPSDIR := $(CURDIR)/$(BUILD)
export OFILES_SRC := main.o me1_vfs.o me1_guest_files.o
export OFILES := $(OFILES_SRC)
export CFLAGS := $(CFLAGS)
export LDFLAGS := $(LDFLAGS)
export LIBS := $(LIBS)
export INCLUDE := -I$(CURDIR)/../vfs $(foreach dir,$(LIBDIRS),-I$(dir)/include) -I$(CURDIR)/$(BUILD)
export LIBPATHS := $(foreach dir,$(LIBDIRS),-L$(dir)/lib)
export NROFLAGS += --nacp=$(CURDIR)/$(TARGET).nacp
include $(DEVKITPRO)/libounce/switch2_rules

.PHONY: all $(BUILD) dist clean
all: $(BUILD) dist

$(BUILD):
	@[ -d $@ ] || mkdir -p $@
	@$(MAKE) --no-print-directory -C $@ -f $(CURDIR)/Makefile

dist: $(BUILD)
	@mkdir -p ../../dist
	@cp $(TARGET).nro ../../dist/runtime-io.nro

clean:
	@rm -rf $(BUILD) $(TARGET).nro $(TARGET).elf $(TARGET).nacp $(TARGET).map ../../dist/runtime-io.nro
else
TOPDIR := $(abspath $(CURDIR)/..)
OUTPUT := $(TOPDIR)/$(TARGET)
VPATH := $(TOPDIR)/source $(TOPDIR)/../vfs
OFILES_SRC := main.o me1_vfs.o me1_guest_files.o
OFILES := $(OFILES_SRC)
INCLUDE := -I$(TOPDIR)/../vfs -I$(DEVKITPRO)/libounce/include -I$(DEVKITPRO)/libnx/include -I$(PORTLIBS)/include -I$(BUILD)
LIBPATHS := -L$(DEVKITPRO)/libounce/lib -L$(DEVKITPRO)/libnx/lib -L$(PORTLIBS)/lib
LD := $(DEVKITPRO)/devkitA64/bin/aarch64-none-elf-gcc
CC := $(LD)
CFLAGS += $(INCLUDE) -D__SWITCH__
include $(DEVKITPRO)/libounce/switch2_rules
DEPENDS := $(OFILES:.o=.d)
all: $(OUTPUT).nro
$(OUTPUT).nro: $(OUTPUT).elf $(OUTPUT).nacp
$(OUTPUT).elf: $(OFILES)
-include $(DEPENDS)
endif
