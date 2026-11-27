#!/usr/bin/env python3
"""Reproduce NRO 49 link; generated tables and sealed corpus are external inputs."""
from pathlib import Path
import hashlib, os, subprocess
root = Path(__file__).resolve().parents[1]
lib = Path('/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a')
env = os.environ.copy()
env.update(DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64', MALLOC_ARENA_MAX='2')
env['PATH'] = '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + env['PATH']
build=root/'runtime/switch/build-56-720-request-ME1';build.mkdir(exist_ok=True)
import shutil
shutil.copyfile('/home/icasula/e2-t530-nro49-link-full/runtime/switch/build-49-phase3-ME1/filelist.txt',build/'filelist.txt')
subprocess.run(['make', '-f', 'Makefile.runtime-lift', '-j2', 'GFX=1', 'GFX_BACKEND=videocore', 'GFX_TARGET=56-720-request-ME1', 'ME1_AUDIO=1', 'HEAP=1', 'NORING=1', 'ME1_NATIVE_2CORE=1', 'T73_SIX_CORE=1', 'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1 -DLIFT_VIDEOOUT_REQUEST_720P=1', 'VIDEOCORE_LIB=' + str(lib), 'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp'], cwd=root/'runtime/switch', env=env, check=True)
