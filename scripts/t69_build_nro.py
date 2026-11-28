#!/usr/bin/env python3
"""Reproduce isolated NRO69 EOS/channel diagnostic link; generated tables and sealed corpus are external inputs."""
from pathlib import Path
import hashlib, os, subprocess
root = Path(__file__).resolve().parents[1]
lib = root/'out/t69/library/libshadps4_videocore_sw2.a'
env = os.environ.copy()
env.update(DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64', MALLOC_ARENA_MAX='2')
env['PATH'] = '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + env['PATH']
build=root/'runtime/switch/build-69-safe-recovery-ME1';build.mkdir(exist_ok=True)
import shutil
for name in ["lift-gen","codex-imports","pd3-gen"]:
 shutil.copytree(Path("/home/icasula/e2-t61-nro61-resource-history/out")/name,root/"out"/name,dirs_exist_ok=True)
shutil.copyfile('/home/icasula/e2-t530-nro49-link-full/runtime/switch/build-49-phase3-ME1/filelist.txt',build/'filelist.txt')
subprocess.run(['make', '-f', 'Makefile.runtime-lift', '-j2', 'GFX=1', 'GFX_BACKEND=videocore', 'GFX_TARGET=69-safe-recovery-ME1', 'ME1_AUDIO=1', 'HEAP=1', 'NORING=1', 'ME1_NATIVE_2CORE=1', 'T73_SIX_CORE=1', 'DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1', 'VIDEOCORE_LIB=' + str(lib), 'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp'], cwd=root/'runtime/switch', env=env, check=True)
