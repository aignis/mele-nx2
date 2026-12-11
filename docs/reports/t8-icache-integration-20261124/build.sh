#!/bin/bash
set -euo pipefail
mkdir -p /home/icasula/e2-icache-integration/out /home/icasula/e2-icache-integration-evidence
for d in lift-gen pd3-gen codex-imports; do ln -sfn "/home/icasula/e2-1080p-official-0e4a093/src/out/$d" "/home/icasula/e2-icache-integration/out/$d"; done
sha256sum /mnt/v/masseffect/me1-sw2/dist/0{1-ME1-videocore-1080p,2-ME1-videocore-O2,3-ME1-videocore-audio,4-ME1-videocore-cache}.nro /mnt/v/masseffect/me1-sw2/out/wt-e2-t8b-cache-rename-sw2/dist/libshadps4_videocore_sw2.a > /home/icasula/e2-icache-integration-evidence/before-sha256.txt
export DEVKITPRO=/opt/devkitpro DEVKITA64=/opt/devkitpro/devkitA64
export PATH=/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:$PATH
cd /home/icasula/e2-icache-integration/runtime/switch
make -f Makefile.runtime-lift -j2 GFX=1 GFX_BACKEND=videocore GFX_TARGET=05-ME1-videocore-icache ME1_AUDIO=1 HEAP=1 NORING=1 'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1' VIDEOCORE_LIB=/mnt/v/masseffect/me1-sw2/out/wt-e2-t8b-cache-rename-sw2/dist/libshadps4_videocore_sw2.a SWITCH_CORPUS_RSP=/mnt/v/masseffect/me1-sw2/out/t1-generic-spin-switch-corpus-20261123/switch-corpus.rsp DUMP_ME1=/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1 > /home/icasula/e2-icache-integration-evidence/build.log 2>&1
