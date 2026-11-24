#!/usr/bin/env bash
set -euo pipefail
export DEVKITPRO=/opt/devkitpro
export DEVKITA64=/opt/devkitpro/devkitA64
export PATH=/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:$PATH
cd /home/icasula/e1-cache-integration/runtime/switch
make -f Makefile.runtime-lift -j2 GFX=1 GFX_BACKEND=videocore GFX_TARGET=04-ME1-videocore-cache ME1_AUDIO=1 HEAP=1 NORING=1 'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1' VIDEOCORE_LIB=/mnt/v/masseffect/me1-sw2/out/wt-e2-t8b-cache-rename-sw2/dist/libshadps4_videocore_sw2.a SWITCH_CORPUS_RSP=/mnt/v/masseffect/me1-sw2/out/t1-generic-spin-switch-corpus-20261123/switch-corpus.rsp DUMP_ME1=/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1
