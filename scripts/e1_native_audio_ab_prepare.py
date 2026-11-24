#!/usr/bin/env python3
"""Build-only legacy reference and one sink ELF for instant/paced control. This script never executes a guest binary or QEMU."""
from pathlib import Path
import argparse,subprocess,shutil,json,hashlib,concurrent.futures,struct
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--resume-build',action='store_true');a=p.parse_args();r=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=a.resume_build)
if not a.resume_build:
 shutil.copytree(a.baseline/'src',out/'src',copy_function=shutil.copy2)
 for name in ['runtime/host/owner_probe.h','runtime/host/owner_audio_metrics.h','runtime/host/lift_audio_silent.c','runtime/host/lift_audio_silent.h']:
  shutil.copy2(r/name,out/'src'/name)
 for name in ['runtime/host/Makefile','runtime/switch/source/lift_hle_io.c']:
  patch=subprocess.check_output(['git','-C',str(r),'diff','db39412','--',name])
  q=subprocess.run(['patch','--batch','--forward','-p1'],cwd=out/'src',input=patch,capture_output=True)
  (out/(Path(name).name+'.patch.log')).write_bytes(q.stdout+q.stderr);assert q.returncode==0,q.stdout+q.stderr
  (out/(Path(name).name+'.patch')).write_bytes(patch)
else:
 for name in ['runtime/host/Makefile','runtime/switch/source/lift_hle_io.c']:
  assert subprocess.check_output(['git','-C',str(r),'diff','db39412','--',name])==(out/(Path(name).name+'.patch')).read_bytes(),name
 for name in ['runtime/host/owner_probe.h','runtime/host/owner_audio_metrics.h','runtime/host/lift_audio_silent.c','runtime/host/lift_audio_silent.h']:
  assert (r/name).read_bytes()==(out/'src'/name).read_bytes(),name
# Both builds use one immutable shared source tree, fresh build directories and the exact original corpus.
base=json.loads((a.baseline/'build-command.json').read_text());commands={}
for enabled,label in [(0,'legacy'),(1,'sink')]:
 cmd=[('BUILD='+str(out/('build-'+label))) if x.startswith('BUILD=') else ('EXTRA_CFLAGS=-DLIFT_YIELD_QUOTA=4096 -DLIFT_WAIT_GRAPH -DLIFT_OWNER_PROBE -DLIFT_SYNC_CHECKS') if x.startswith('EXTRA_CFLAGS=') else x for x in base]+['HOST_AUDIO_PACED='+str(enabled)]
 commands[label]=cmd
 (out/('build-'+label)).mkdir(exist_ok=True)
(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
def build(label):
 log=out/('build-'+label+'.log')
 if log.exists():
  i=0
  while (out/('build-'+label+'.previous-'+str(i)+'.log')).exists():i+=1
  shutil.copy2(log,out/('build-'+label+'.previous-'+str(i)+'.log'))
 with (out/('build-'+label+'.log')).open('w') as f:q=subprocess.run(commands[label],cwd=out/'src/runtime/host',stdout=f,stderr=subprocess.STDOUT)
 return label,q.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=dict(pool.map(build,['legacy','sink']))
(out/'build-results.json').write_text(json.dumps(results,indent=2)+'\n');assert all(x==0 for x in results.values()),results
# Sink now contains the reviewed-request adaptation; record its exact source hash.
sources={str(p.relative_to(out/'src')):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((out/'src').rglob('*')) if p.is_file()}
(out/'shared-sources.json').write_text(json.dumps(sources,indent=2)+'\n')
artifacts={}
for label in ['legacy','sink']:
 binary=out/('build-'+label)/'lift-host';undefined=subprocess.check_output(['aarch64-linux-gnu-nm','-u',str(binary)]);(out/(label+'-undefined.txt')).write_bytes(undefined);assert not undefined
 artifacts[label]=dict(path=str(binary),bytes=binary.stat().st_size,sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
common=dict(seconds=90,hard_watchdog_seconds=94,stall_after_first_flip_seconds=30,cpu=0,native_threads=1,quota=4096,tier2=0,sampling_ms=1000,worker_sampling_every=1,owner_word='0x2675e20',owner_depth='0x2675e28',ring_base='0x2675aa8',ring_channels='0x2675a98')
future={}
for mode,backpressure in [('instant','0'),('paced','1')]:
 future[mode]=['python3',str(r/'scripts/e1_native_owner_run.py'),'--binary',artifacts['sink']['path'],'--image',str((a.baseline/'../e1-step3b-waitgraph/guest_image.bin').resolve()),'--output',str(out/('run-'+mode)),'--seconds','90','--ring-base',common['ring_base'],'--ring-channels',common['ring_channels'],'--callback-return','0x5f0cd8','--threshold-back','0x40','--audio-backpressure',backpressure]
normalize=lambda c:[('<output>' if i and c[i-1]=='--output' else '<mode>' if i and c[i-1]=='--audio-backpressure' else x) for i,x in enumerate(c)]
assert normalize(future['instant'])==normalize(future['paced'])
plan=dict(status='PREPARED_NOT_EXECUTED_PENDING_CLOSING_REVIEW',base='13ec2d0fd6f1bedf6afc4d61b77ca65a9386070f',sink_origin='a09e720f06f0e9ca8011ebcb34114483ba9d557e',common=common,artifacts=artifacts,causal_modes={'instant':dict(artifact='sink',ME1_HOST_AUDIO_BACKPRESSURE='0'),'paced':dict(artifact='sink',ME1_HOST_AUDIO_BACKPRESSURE='1')},legacy=dict(artifact='legacy',scope='separate historical reference, not a one-variable control'),future_commands=future,execution_order=['instant','paced'],parallel_guest_execution=False,primary_comparison_window='first 30 seconds after each first completed flip, censored if cut short',metrics=['flip timestamps/gaps and common window','owner word/depth/per-slot phase/chain','paired ring and saved callback threshold','per-open scalar cadence, normalized frames, drops invalidate cadence'],review_points=['audio strict captured under io_lock; sink entry and reset outside it','LIFT_SYNC_CHECKS active in runtime and generated HLE; assert before sink entry and wait','same ELF, same validation/return code: only deadline backpressure differs','legacy OFF preserved separately; no ME1 run before closing review'])
(out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps(plan,indent=2))
