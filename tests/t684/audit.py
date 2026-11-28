#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,re
r=Path(__file__).resolve().parents[2];o=r/'out/t684';base='02ecff964c34075fc35d88b96169b1108327894e'
def old(f):return subprocess.check_output(['git','-C',str(r),'show',base+':runtime/switch/source/'+f],text=True)
s=(r/'runtime/switch/source/lift_audio_sw2.c').read_text().replace('#include "lift_audio_cadence.h"'+chr(10),'')
for line in list(s.splitlines(True)):
 if any(x in line for x in ['uint64_t wait_begin=','lift_audio_cadence_release(','if(buffering)lift_audio_cadence_hold(','uint64_t submit_begin=','lift_audio_cadence_begin(','if(active())lift_audio_cadence_retry(','else lift_audio_cadence_retry(','lift_audio_cadence_end(','lift_audio_cadence_pop(','lift_audio_cadence_played(']):s=s.replace(line,'')
s=s.replace(',unsigned device_buffer) {',') {').replace('mix_pop(dst,last,valid,next_idx)','mix_pop(dst,last,valid)')
s=s.replace(' lift_audio_cadence_empty(i,lift_audio_cadence_ns());','')
assert s==old('lift_audio_sw2.c'),'Audio behavior changed beyond observers'
for f in ['lift_audio_core.c','lift_audio_core.h','lift_audio3d_upstream.inc','lift_hle_io.c','lift_audio_session.c','lift_sync.c']:
 assert (r/'runtime/switch/source'/f).read_text()==old(f),f
h=(r/'runtime/switch/source/lift_audio_diag.h').read_text().replace(' + 34u)',' )').replace('32u )','32u)');assert h==old('lift_audio_diag.h')
allowed={'lift_audio_sw2.c','lift_audio3d.cpp','lift_audio_diag.c','lift_audio_diag.h','lift_audio_cadence.h','lift_audio_cadence.inc'}
changed=subprocess.check_output(['git','-C',str(r),'diff','--name-only',base,'--','runtime'],text=True).splitlines();assert all(Path(f).name in allowed for f in changed)
rows=[]
for arch in ['host','aarch64']:
 for mode in range(5):
  log=(o/arch/(str(mode)+'.log')).read_text();summary=log.splitlines()[-1];assert 'PASS' in summary;rows.append(dict(arch=arch,mode=mode,summary=summary))
physical=Path('/home/icasula/e4-ftp-20261128/nro64-build-937821efddcc6055ea215691965e2be2/5ff3460f339f6c0fbdc19fcf9e806586/t8-telemetry.log')
sha=hashlib.sha256(physical.read_bytes()).hexdigest();assert sha=='bb558c5a424540348d42228304a39ea4466112c204e78ab064ef54cf188561c3'
subprocess.run(['python3',str(r/'tests/t64/metrics.py'),str(physical),'--output',str(o/'run64-metrics.json')],check=True,stdout=subprocess.DEVNULL)
metrics=json.loads((o/'run64-metrics.json').read_text());iv=[x for x in metrics['intervals'] if 18<=x['batch']<=26]
assert sum(x['dt_ms'] for x in iv)==47346 and sum(x['accepted_delta']['1'] for x in iv)==2142208
assert all(x['accepted_delta']['0']==0 for x in iv)
assert sum(x['zeros'] for x in iv)==132608 and sum(x['underruns'] for x in iv)==92
lines=physical.read_text().splitlines();stats=dict(re.findall(r'(\w+)=([^ ]+)',[x for x in lines if ' LIFT_AUDIO_STATS ' in x][-1]))
assert (int(stats['device_samples'])-int(stats['device_pcm_samples']))//2==int(stats['zero_frames'])+int(stats['initial_zero'])==175616
proc=subprocess.check_output(['python3',str(r/'tests/t684/procedure.py')],text=True)
report=dict(base=base,scope='Observation only; PCM, queues, rebuffer, synchronization and mixture policy preserved.',criteria=json.loads(proc),tests=rows,switch=json.loads((o/'switch/switch-objects.json').read_text()),physical_candidate_tested=False,physical_telemetry_sha256=sha,device_non_pcm_frames=175616,session=json.loads((o/'session-instrumented/results.json').read_text()))
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
branch=subprocess.check_output(['git','-C',str(r),'branch','--show-current'],text=True).strip()
status=subprocess.check_output(['git','-C',str(r),'status','--porcelain'],text=True)
remote=subprocess.check_output(['git','-C',str(r),'ls-remote','origin','refs/heads/'+branch],text=True).split()
report.update(commit=head,branch=branch,tree_clean=not status,remote_verified=bool(remote and remote[0]==head),
 predecessor='101ee27063cfda93c0622495cc1fd2162261de1a',
 nro_generated=False,ftp_performed=False,
 integration=dict(rebuild_objects=list(report['switch']),
  reason='cadence declarations/implementation affect audio3d, backend and diagnostics; diagnostic header consumer session rebuilt conservatively. Snapshot ABI unchanged.',
  source_hashes={str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (r/'runtime/switch/source').glob('lift_audio*') if f.is_file()},
  physical_cause='Pending; no new physical telemetry or causal attribution.',
  correlation_test='host/AArch64-QEMU mode4: two Audio3d ports mapped to slots1/2, different cadences, nine 5s intervals; accepted/Push deltas, queued and in-flight PCM conservation; effective buffer modes0/1/2 verified'))
(o/'delivery.json').write_text(json.dumps(report,indent=2)+chr(10));print('T684_POLICY_ABI_SCOPE_AND_EVIDENCE_PASS')
