#!/usr/bin/env python3
"""Reuse the preserved ARM64 QEMU/ICD/layer bank for a standalone VA probe."""
import argparse,fcntl,json,os,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BANK=Path('/home/icasula/e1-t1309-vulkan');BASE=Path('/home/icasula/e1-t590-native-inputs/out/t285')
p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
source=Path(__file__).with_name('va_probe.c');lib=BASE/'sysroot/usr/lib/aarch64-linux-gnu'
cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(BASE/'sysroot'),'-O2',str(source),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include','-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lvulkan','-o',str(out/'va-probe')]
(out/'build-command.json').write_text(json.dumps(cmd,indent=2))
with (out/'build.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
cmd=json.loads((BANK/'out/t1309/sync-gate/command.json').read_text());cmd[-1]=str(out/'va-probe')
for i,v in enumerate(cmd):
 if v.startswith('VK_LAYER_SETTINGS_PATH='):cmd[i]='VK_LAYER_SETTINGS_PATH='+str(out)
(out/'vk_layer_settings.txt').write_bytes((BANK/'out/t1309/sync-gate/vk_layer_settings.txt').read_bytes())
(out/'command.json').write_text(json.dumps(cmd,indent=2))
with Path('/home/icasula/qemu-bank.lock').open('r+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);old=json.load(lock);assert not old.get('owner'),old
 def owner(v):lock.seek(0);lock.truncate();json.dump(v,lock);lock.flush()
 owner(dict(owner='E1 T1356 VA gate',pid=os.getpid()))
 try:
  q=subprocess.run(cmd,capture_output=True,text=True,cwd=out,timeout=60)
  (out/'stdout.log').write_text(q.stdout);(out/'stderr.log').write_text(q.stderr)
  result=dict(rc=q.returncode,signal=-q.returncode if q.returncode<0 else None,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),scope='llvmpipe instrumentation only; no OunceVK heap conclusions',validation_errors='Validation Error:' in q.stdout+q.stderr,layer_active='Khronos Validation Layer Active:' in q.stdout+q.stderr,sync_active='Current Enables: VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION.' in q.stdout+q.stderr,bda_tested='BDA id=1 address=0x' in q.stdout,sparse_unbound_created='SPARSE created=1 bound=0 allocated=0 submitted=0' in q.stdout,sparse_bda_queried='SPARSE_BDA address=0x' in q.stdout)
  (out/'result.json').write_text(json.dumps(result,indent=2));print(q.stdout);print(json.dumps(result));assert q.returncode==0 and not result['validation_errors'] and result['layer_active'] and result['sync_active']
 finally:owner(dict(owner=None,status='released',previous_owner='E1 T1356 VA gate'))
