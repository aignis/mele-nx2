#!/usr/bin/env bash
set -euo pipefail
export DEVKITPRO=/opt/devkitpro DEVKITA64=/opt/devkitpro/devkitA64
export PATH=/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:$PATH
cd /home/icasula/e2-integration-09-b5-2c0-oom/runtime/switch
make -f Makefile.runtime-lift -j2 GFX=1 GFX_BACKEND=videocore GFX_TARGET=10-ME1-videocore-gc-profile-oom ME1_AUDIO=1 HEAP=1 NORING=1 'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1' VIDEOCORE_LIB=/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate10-library/libshadps4_videocore_sw2.a SWITCH_CORPUS_RSP=/mnt/v/masseffect/me1-sw2/out/t1-generic-spin-switch-corpus-20261123/switch-corpus.rsp DUMP_ME1=/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1 'CC=python3 /home/icasula/e2-integration-09-b5-2c0-oom/scripts/e2_build10_receipt.py compile /opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc' 'CXX=python3 /home/icasula/e2-integration-09-b5-2c0-oom/scripts/e2_build10_receipt.py compile /opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++' 'LD=python3 /home/icasula/e2-integration-09-b5-2c0-oom/scripts/e2_build10_receipt.py link /opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++'
