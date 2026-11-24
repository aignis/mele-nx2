#!/usr/bin/env python3
"""Build-only OFF/ON pair. This script never executes a guest binary or QEMU."""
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
for enabled,label in [(0,'off'),(1,'on')]:
 cmd=[('BUILD='+str(out/('build-'+label))) if x.startswith('BUILD=') else x for x in base]+['HOST_AUDIO_PACED='+str(enabled)]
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
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=dict(pool.map(build,['off','on']))
(out/'build-results.json').write_text(json.dumps(results,indent=2)+'\n');assert all(x==0 for x in results.values()),results
# Verify sink files imported exactly; never rebuild/modify the branch under independent review.
for name in ['runtime/host/lift_audio_silent.c','runtime/host/lift_audio_silent.h']:
 accepted=subprocess.check_output(['git','-C',str(r),'show','a09e720f:'+name]);assert (out/'src'/name).read_bytes()==accepted
sources={str(p.relative_to(out/'src')):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((out/'src').rglob('*')) if p.is_file()}
(out/'shared-sources.json').write_text(json.dumps(sources,indent=2)+'\n')
artifacts={}
for label in ['off','on']:
 binary=out/('build-'+label)/'lift-host';undefined=subprocess.check_output(['aarch64-linux-gnu-nm','-u',str(binary)]);(out/(label+'-undefined.txt')).write_bytes(undefined);assert not undefined
 artifacts[label]=dict(path=str(binary),bytes=binary.stat().st_size,sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
common=dict(seconds=90,hard_watchdog_seconds=94,stall_after_first_flip_seconds=30,cpu=0,native_threads=1,quota=4096,tier2=0,sampling_ms=1000,worker_sampling_every=1,owner_word='0x2675e20',owner_depth='0x2675e28',ring_base='0x2675aa8',ring_channels='0x2675a98')
future={}
for label in ['off','on']:
 future[label]=['python3',str(r/'scripts/e1_native_owner_run.py'),'--binary',artifacts[label]['path'],'--image',str((a.baseline/'../e1-step3b-waitgraph/guest_image.bin').resolve()),'--output',str(out/('run-'+label)),'--seconds','90','--ring-base',common['ring_base'],'--ring-channels',common['ring_channels'],'--callback-return','0x5f0cd8','--threshold-back','0x40']
plan=dict(status='PREPARED_NOT_EXECUTED_PENDING_SINK_REVIEW',sink_commit='a09e720f06f0e9ca8011ebcb34114483ba9d557e',base='db39412a5dfde5578976b2657480deee935710f0',common=common,artifacts=artifacts,future_commands=future,execution_order=['off','on'],parallel_guest_execution=False,primary_comparison_window='first 30 seconds after each first completed flip, censored if cut short',metrics=['completed flips/timestamps/gaps','owner word/depth paired endpoints and per-slot phase/guest chain','ring paired fields with signed availability/threshold derived offline','audio scalar call counts, configured frames/channels/rate, service time and completion-gap histogram'],review_points=['sink review pending','Step3b io_lock retained identically in both variants; paced wait holds it','cadence is submitted frames and call timing, not proof of physical playback','HOST_AUDIO_PACED includes a09 return-unit/validation semantics, not timing alone'])
(out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps(plan,indent=2))
