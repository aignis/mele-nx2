#!/usr/bin/env python3
"""Reproduce NRO 49 link; generated tables and sealed corpus are external inputs."""
from pathlib import Path
import hashlib, os, subprocess
root = Path(__file__).resolve().parents[2]
lib = Path('/home/icasula/e3-t529-nro49-build/libshadps4_videocore_sw2.a')
assert hashlib.sha256(lib.read_bytes()).hexdigest() == '03708dd3f57b8e17ca0ea870e076f5154edca0cd35e776b8d964607405269967'
env = os.environ.copy()
env.update(DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64', MALLOC_ARENA_MAX='2')
env['PATH'] = '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + env['PATH']
subprocess.run(['make', '-f', 'Makefile.runtime-lift', '-j2', 'GFX=1', 'GFX_BACKEND=videocore', 'GFX_TARGET=49-phase3-ME1', 'ME1_AUDIO=1', 'HEAP=1', 'NORING=1', 'ME1_NATIVE_2CORE=1', 'T73_SIX_CORE=1', 'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1', 'VIDEOCORE_LIB=' + str(lib), 'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp'], cwd=root/'runtime/switch', env=env, check=True)
