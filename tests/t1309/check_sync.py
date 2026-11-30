#!/usr/bin/env python3
"""Reproduce the ARM64 positive/negative sync gate with the approved local layer."""
import argparse,fcntl,hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BASE=Path('/home/icasula/e1-t590-native-inputs/out/t285')
ap=argparse.ArgumentParser();ap.add_argument('output',type=Path);a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
layer=ROOT/'out/t1309/validation-arm64';lib=BASE/'sysroot/usr/lib/aarch64-linux-gnu'
settings='khronos_validation.validate_sync = true\nkhronos_validation.enables = VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION_EXT\nkhronos_validation.report_flags = info,warn,perf,error\nkhronos_validation.debug_action = VK_DBG_LAYER_ACTION_LOG_MSG\nkhronos_validation.log_filename = stdout\n'
(out/'vk_layer_settings.txt').write_text(settings)
cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(BASE/'sysroot'),'-O2',str(ROOT/'tests/t1309/sync_gate.c'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include','-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lvulkan','-o',str(out/'sync-gate')]
(out/'build-command.json').write_text(json.dumps(cmd,indent=2))
with (out/'build.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
cmd=json.loads((BASE/'query-01/run-command.json').read_text());cmd[-1]=str(out/'sync-gate')
for i,value in enumerate(cmd):
 if value.startswith('LD_LIBRARY_PATH='):cmd[i]='LD_LIBRARY_PATH='+str(layer/'usr/lib/aarch64-linux-gnu')+':'+value.split('=',1)[1]
for k,v in {'VK_LAYER_PATH':str(layer/'usr/share/vulkan/explicit_layer.d'),'VK_INSTANCE_LAYERS':'VK_LAYER_KHRONOS_validation','VK_LAYER_ENABLES':'VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION_EXT','VK_LAYER_SETTINGS_PATH':str(out),'VK_LOADER_DEBUG':'layer'}.items():cmd[-1:-1]=['-E',k+'='+v]
(out/'command.json').write_text(json.dumps(cmd,indent=2))
with Path('/home/icasula/qemu-bank.lock').open('r+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);old=json.load(lock);assert not old.get('owner'),old
 def owner(value):lock.seek(0);lock.truncate();json.dump(value,lock);lock.flush()
 owner({'owner':'E1 T1309 sync gate','pid':os.getpid()})
 try:
  q=subprocess.run(cmd,capture_output=True,text=True,cwd=out,timeout=60)
  (out/'stdout.log').write_text(q.stdout);(out/'stderr.log').write_text(q.stderr)
  ok=q.returncode==0 and 'GATE_NEGATIVE sync_waw=1 submitted=0' in q.stdout and 'GATE_POSITIVE queue_idle=1 words=1024 mismatches=0 extra_sync_hazards=0' in q.stdout and 'Current Enables: VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION.' in q.stdout and 'Inserted device layer "VK_LAYER_KHRONOS_validation"' in q.stderr
  result={'rc':q.returncode,'passed':ok,'sha256':hashlib.sha256((ROOT/'tests/t1309/sync_gate.c').read_bytes()).hexdigest(),'scope':'fixture only, not guest/movie proof'};(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));assert ok
 finally:owner({'owner':None,'status':'released','previous_owner':'E1 T1309 sync gate'})
