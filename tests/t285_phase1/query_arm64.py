#!/usr/bin/env python3
"""Compile a local capability query and execute it under the exclusive QEMU lock."""
import argparse,fcntl,hashlib,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--sysroot',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False);here=Path(__file__).resolve().parent
sysroot=a.sysroot.resolve();lib=sysroot/'usr/lib/aarch64-linux-gnu';exe=a.output.resolve()/'vulkan-query'
cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(sysroot),'-O2',str(here/'vulkan_query.c'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include','-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lvulkan','-o',str(exe)]
r=subprocess.run(cmd,capture_output=True,text=True);(a.output/'build.log').write_text(r.stdout+r.stderr)
(a.output/'build-command.json').write_text(json.dumps(cmd,indent=2));r.check_returncode()
with open('/home/icasula/qemu-bank.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 previous=Path(lock.name).read_text().strip()
 if previous and json.loads(previous).get('owner'):raise SystemExit('BANK_RESERVED')
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:
   if Path(os.fsdecode((proc/'cmdline').read_bytes().split(b'\0')[0])).name.startswith('qemu-'):raise SystemExit('QEMU_ALREADY_RUNNING')
  except OSError:pass
 def owner(value):
  lock.seek(0);lock.truncate();json.dump(value,lock);lock.flush()
 owner(dict(owner='E1 T590 Vulkan query',pid=os.getpid(),exclusive=True))
 try:
  icds=list((sysroot/'usr/share/vulkan/icd.d').glob('*lvp*'));assert len(icds)==1
  cmd=['qemu-aarch64-static','-cpu','neoverse-n2','-L',str(sysroot),'-E','VK_DRIVER_FILES='+str(icds[0]),'-E','VK_ICD_FILENAMES='+str(icds[0]),'-E','LD_LIBRARY_PATH='+str(lib)+':'+str(sysroot/'usr/lib/llvm-19/lib'),'-E','LP_NUM_THREADS=2',str(exe)]
  (a.output/'run-command.json').write_text(json.dumps(cmd,indent=2))
  with (a.output/'query.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=60)
  result=dict(rc=r.returncode,binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),scope='actual Vulkan queries in QEMU ARM64; no game rendering or import allocation proof')
  (a.output/'result.json').write_text(json.dumps(result,indent=2));print((a.output/'query.log').read_text());r.check_returncode()
 finally:owner(dict(owner=None,status='released',previous_owner='E1 T590 Vulkan query',pid=None,exclusive=False))
