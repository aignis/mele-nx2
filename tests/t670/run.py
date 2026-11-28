#!/usr/bin/env python3
"""Exercise real routed hle_dispatch, Audio3d adapter/mixer and AudioOut with rank checks.
The base60 negative control must abort; the candidate must preserve PCM/queue/error tests.
"""
from pathlib import Path
import subprocess, json, hashlib, os, signal, shutil
r=Path(__file__).resolve().parents[2]; out=r/'out/t670';out.mkdir(parents=True,exist_ok=True)
src=r/'runtime/switch/source'
def run(cmd, **kw):
 p=subprocess.run([str(x) for x in cmd],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,cwd=r,**kw)
 if p.returncode: raise RuntimeError(str(cmd)+'\n'+p.stdout)
 return p.stdout
base=run(['git','show','125666cc:runtime/bare/libc_shims.c'])
report=[]
cross=shutil.which('aarch64-linux-gnu-g++')
if not cross:
 cross=str(out/'toolchain/usr/bin/aarch64-linux-gnu-g++-13')
 assert Path(cross).exists(), 'Install g++-aarch64-linux-gnu, or extract GCC13 cross C++ packages into out/t670/toolchain'

for arch,cc,cxx,prefix in [('host','gcc','g++',[]),('aarch64','aarch64-linux-gnu-gcc',cross,['qemu-aarch64-static'])]:
 for variant,data in [('base60',base),('fixed',(r/'runtime/bare/libc_shims.c').read_text(encoding='utf-8-sig'))]:
  b=out/(arch+'-'+variant);b.mkdir(exist_ok=True)
  raw=b/'raw.c';raw.write_text(data)
  # Use the production IO routing transform. Enable its existing host-only stubs
  # on AArch64 Linux too, and keep the contract's small guest arena bound.
  shim=run(['sed','-f',r/'runtime/host/host_io_patch.sed',raw])
  shim=shim.replace('#if !defined(__aarch64__) && !defined(ME1_SERVICE_TEST)', '#if !defined(ME1_SERVICE_TEST)')
  shim=shim.replace('#define GUEST_SIZE (3584u * 1024u * 1024u)', '#define GUEST_SIZE 65536u')
  (b/'shim.c').write_text(shim)
  fixture=(r/'tests/t55_audio/test_hle.c').read_text()
  fixture=fixture.replace('static _Alignas(8) unsigned char mem[65536];', '_Alignas(8) unsigned char guest[65536];\n#define mem guest')
  fixture='#include "dispatch_fixture.h"\n'+fixture
  (b/'fixture.c').write_text(fixture)
  crossflags=['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-B/usr/aarch64-linux-gnu/lib/','-L'+str(out/'toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13'),'-L/usr/aarch64-linux-gnu/lib','-isystem','/usr/aarch64-linux-gnu/include'] if prefix else []
  flags=crossflags+['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-DME1_AUDIO','-DME1_IO_NO_MAILBOX','-DLIFT_SYNC_CHECKS','-I'+str(src),'-I'+str(r/'tests/t670'),'-I'+str(r/'runtime/bare')]
  objects=[]
  for source in [b/'shim.c',b/'fixture.c',*[src/(n+'.c') for n in ['lift_hle_io','lift_audio_core','lift_audio_diag','lift_rumble','lift_sync']],src/'lift_audio3d.cpp']:
   obj=b/(source.stem+'.o'); cpp=source.suffix=='.cpp'
   log=run([cxx if cpp else cc,*flags,*(['-std=c++20','-fno-exceptions'] if cpp else ['-std=gnu11']),'-c',source,'-o',obj]);objects.append(obj)
  exe=b/'test';run([cxx,*crossflags,*objects,'-Wl,--gc-sections','-Wl,--wrap=abort','-pthread',*(['-static'] if prefix else []),'-o',exe])
  p=subprocess.run([*prefix,str(exe)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
  (b/'test.log').write_text(p.stdout)
  expected=p.returncode==-signal.SIGABRT and 'T670_ABORT name=sceAudio3dInitialize depth=1 rank=50' in p.stdout if variant=='base60' else p.returncode==0 and 'AUDIO3D_INIT_PCM_GAIN_QUEUE_PUSH_ERROR_CLOSE_REOPEN_PASS' in p.stdout
  report.append(dict(arch=arch,variant=variant,returncode=p.returncode,pass_=expected,binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
  print(report[-1],flush=True)
  (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
  assert expected,p.stdout
