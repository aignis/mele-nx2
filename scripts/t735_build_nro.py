#!/usr/bin/env python3
"""Reproduce isolated NRO70 audio link; generated tables and sealed corpus are external inputs."""
from pathlib import Path
import hashlib, os, subprocess
root = Path(__file__).resolve().parents[1]
lib = Path('/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a')
env = os.environ.copy()
env.update(DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64', MALLOC_ARENA_MAX='2')
env['PATH'] = '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + env['PATH']
build=root/'runtime/switch/build-70-audio-observable-ME1';build.mkdir(exist_ok=True)
import shutil
for name in ["lift-gen","codex-imports","pd3-gen"]:
 shutil.copytree(Path("/home/icasula/e2-integration-me1/out")/name,root/"out"/name,dirs_exist_ok=True)
shutil.copyfile('/home/icasula/e2-t530-nro49-link-full/runtime/switch/build-49-phase3-ME1/filelist.txt',build/'filelist.txt')

receipt = __import__('json').loads(Path('/home/icasula/e1-t731-audio-observable/out/t731/delivery.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for src,h in receipt['source_hashes'].items():
 local=root/Path(src).relative_to('/home/icasula/e1-t731-audio-observable')
 assert sha(local)==h,str(local)
base=Path('/home/icasula/e2-t68-nro68-audio-timing/runtime/switch/build-68-audio-timing-ME1')
for src in base.iterdir():
 if src.is_file() and src.suffix not in ['.elf','.map','.nro']: shutil.copy2(src,build/src.name)
assert len(receipt['objects'])==7
for name,data in receipt['objects'].items():
 assert sha(Path(data['depfile']))==data['depfile_sha256']
 src=Path(data['path']); assert sha(src)==data['sha256']
 shutil.copy2(src,build/name)
for obj in build.glob('*.o'): obj.touch()

subprocess.run(['make', '-f', 'Makefile.runtime-lift', '-j2', 'GFX=1', 'GFX_BACKEND=videocore', 'GFX_TARGET=70-audio-observable-ME1', 'ME1_AUDIO=1', 'HEAP=1', 'NORING=1', 'ME1_NATIVE_2CORE=1', 'T73_SIX_CORE=1', 'DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1', 'VIDEOCORE_LIB=' + str(lib), 'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp'], cwd=root/'runtime/switch', env=env, check=True)

for name,data in receipt['objects'].items(): assert sha(build/name)==data['sha256'],name

(root/'out/t735/uniform-objects.json').write_text(__import__('json').dumps(receipt,indent=2))
