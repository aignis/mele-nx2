#!/usr/bin/env python3
"""Actual portable diagnostic core + POSIX provider under QEMU, without a fake Vulkan provider.
This unit test is not a game/render smoke.
"""
import argparse,fcntl,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('bank',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
results=json.loads((a.bank/'compile-results.json').read_text());needed=['linux_diagnostic_core.cpp','linux_diagnostics.cpp','lift_session.c'];objects=[]
for name in needed:
 row=next(x for x in results if Path(x['source']).name==name);assert row['rc']==0;objects.append(row['object'])
source=a.output/'driver.cpp';source.write_text('''#include "linux_diagnostics.h"
#include <cstdlib>
int main(){t196_init();t537_work(0);t33_submit(42,0);t537_allocate(4096,0,-2,17);t33_fatal("T590_PORT_TEST",-4);std::_Exit(37);}
''')
# t196 owns its existing public declarations, after the common plain C declarations.
source.write_text('#include "t196_buffer_diag.h"\n'+source.read_text())
flags=json.loads((a.bank/'flags.json').read_text());obj=a.output/'driver.o'
cmd=['clang++-19',*flags,'-c',str(source),'-o',str(obj)]
with (a.output/'compile.log').open('w') as log:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
sysroot=a.bank/'sysroot';lib=sysroot/'usr/lib/aarch64-linux-gnu';llvm=sysroot/'usr/lib/llvm-19/lib';exe=a.output.resolve()/'driver'
cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(sysroot),'-pthread','-no-pie','-Wl,--gc-sections',str(obj),*objects,'-L'+str(lib),'-L'+str(llvm),'-Wl,-rpath-link,'+str(lib),'-Wl,-rpath-link,'+str(llvm),'-lc++','-lc++abi','-lc++experimental','-lm','-ldl','-o',str(exe)]
(a.output/'link-command.json').write_text(json.dumps(cmd,indent=2))
with (a.output/'link.log').open('w') as log:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
with open('/home/icasula/qemu-bank.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);old=Path(lock.name).read_text().strip()
 if old and json.loads(old).get('owner'):raise SystemExit('BANK_RESERVED')
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:
   if Path(os.fsdecode((proc/'cmdline').read_bytes().split(b'\0')[0])).name.startswith('qemu-'):raise SystemExit('QEMU_ALREADY_RUNNING')
  except OSError:pass
 def owner(data):lock.seek(0);lock.truncate();json.dump(data,lock);lock.flush()
 owner({'owner':'E1 T590 diagnostic unit','pid':os.getpid(),'exclusive':True})
 try:
  run=a.output.resolve()/'run';run.mkdir()
  cmd=['qemu-aarch64-static','-cpu','neoverse-n2','-L',str(sysroot),'-E','LD_LIBRARY_PATH='+str(lib)+':'+str(llvm),str(exe)]
  with (a.output/'run.log').open('w') as log:proc=subprocess.run(cmd,cwd=run,stdout=log,stderr=subprocess.STDOUT,timeout=60)
  assert proc.returncode==37,proc.returncode
  fatal=next(run.rglob('t8-fatal.log'));text=fatal.read_text()
  for marker in ['operation=T590_PORT_TEST result=-4','T33_SUBMIT seq=1 tick=42','draws=1 dispatches=0','T537_ALLOC seq=1','size=4096 duration_ns=17','T537_DUMP_END submit_latest=1 allocation_latest=1']:assert marker in text,marker
  assert list(run.rglob('session.partial'))
  (a.output/'result.json').write_text(json.dumps({'rc':proc.returncode,'fatal':str(fatal),'real_posix_persistence':True,'records_verified':True,'game_render_smoke':False},indent=2))
  print('PASS actual ARM64 core persisted submit/allocation/fatal through real POSIX session')
 finally:owner({'owner':None,'status':'released','previous_owner':'E1 T590 diagnostic unit','pid':None,'exclusive':False})
