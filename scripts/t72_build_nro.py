#!/usr/bin/env python3
"""Reproduce diagnostic NRO71 over exact NRO65 with T698/T701; generated tables and sealed corpus are external inputs."""
from pathlib import Path
import hashlib, os, subprocess
root = Path(__file__).resolve().parents[1]
lib = root/'out/t72/library/libshadps4_videocore_sw2.a'
env = os.environ.copy()
env.update(DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64', MALLOC_ARENA_MAX='2')
env['PATH'] = '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + env['PATH']
build=root/'runtime/switch/build-72-all-in-one-ME1';build.mkdir(exist_ok=True)
import shutil
for name in ['lift-gen','codex-imports','pd3-gen']:
 shutil.copytree(Path('/home/icasula/e2-integration-me1/out')/name,root/'out'/name,dirs_exist_ok=True)
shutil.copyfile('/home/icasula/e2-t530-nro49-link-full/runtime/switch/build-49-phase3-ME1/filelist.txt',build/'filelist.txt')

import json
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
e3=Path('/home/icasula/e3-t701-fixed720-consumer/out/t701/physical')
corpus=root/'out/t72/corpus'
if not corpus.exists(): subprocess.run(['python3',str(root/'tests/t701/probe_corpus.py'),'/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources',str(corpus)],check=True)
assert json.loads((corpus/'receipt.json').read_text())==json.loads((e3/'corpus/receipt.json').read_text())
rsp=Path('/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp').read_text()
checks={}
for f in corpus.glob('*.s'):
 assert sha(f)==sha(e3/'corpus'/f.name)
 obj=e3/'corpus'/f.with_suffix('.o').name
 entry=next(x for x in json.loads((e3/'corpus-switch.json').read_text()) if x['source']==f.name)
 assert sha(obj)==entry['sha256']
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-MD','-MF',str(corpus/(obj.name+'.d')),'-c',str(f),'-o',str(corpus/obj.name)]
 subprocess.run(cmd,check=True)
 import re
 rsp,n=re.subn(r'[^\s"]*/'+obj.name,str(corpus/obj.name),rsp)
 assert n==1,(obj,n)
 checks[obj.name]=sha(obj)
(root/'out/t72/switch-corpus.rsp').write_text(rsp)
(root/'out/t72/guest-objects.json').write_text(json.dumps(checks,indent=2))
original={x['name']:x['sha256'] for x in json.loads((root/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']}
overlay={n:dict(path=str(corpus/n),sha256=h,original_sha256=original[n]) for n,h in checks.items()}
receipt=root/'out/t72/corpus-overlay.json';receipt.write_text(json.dumps(overlay,indent=2))
env['T701_CORPUS_RECEIPT']=str(receipt)


subprocess.run(['make', '-f', 'Makefile.runtime-lift', '-j2', 'GFX=1', 'GFX_BACKEND=videocore', 'GFX_TARGET=72-all-in-one-ME1', 'ME1_AUDIO=1', 'HEAP=1', 'NORING=1', 'ME1_NATIVE_2CORE=1', 'T73_SIX_CORE=1', 'DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1', 'VIDEOCORE_LIB=' + str(lib), 'SWITCH_CORPUS_RSP=/home/icasula/e2-t72-all-in-one/out/t72/switch-corpus.rsp'], cwd=root/'runtime/switch', env=env, check=True)
