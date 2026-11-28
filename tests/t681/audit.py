#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,re
r=Path(__file__).resolve().parents[2];o=r/'out/t681';o.mkdir(parents=True,exist_ok=True)
f=Path('/home/icasula/e4-ftp-20261128/nro64-build-937821efddcc6055ea215691965e2be2/5ff3460f339f6c0fbdc19fcf9e806586/t8-telemetry.log')
assert hashlib.sha256(f.read_bytes()).hexdigest()=='bb558c5a424540348d42228304a39ea4466112c204e78ab064ef54cf188561c3'
subprocess.run(['python3',str(r/'tests/t64/metrics.py'),str(f),'--output',str(o/'metrics.json')],check=True)
m=json.loads((o/'metrics.json').read_text());iv=m['intervals']
assert m['identity']==dict(build='937821efddcc6055ea215691965e2be2',run='5ff3460f339f6c0fbdc19fcf9e806586')
overlap=[x for x in iv if 12<=x['batch']<=16]
assert all(x['accepted_delta']['0']>0 and x['accepted_delta']['1']>0 and not x['underruns'] and not x['zeros'] for x in overlap)
only3d=[x for x in iv if 18<=x['batch']<=26]
assert all(not x['accepted_delta']['0'] and x['accepted_delta']['1']>0 and x['underruns']>0 for x in only3d)
# One production TU changes. No converter, upstream Audio3d, dispatch, EOS or GPU changes.
changed=subprocess.check_output(['git','-C',str(r),'diff','--name-only','b68c1e18','--','runtime'],text=True).splitlines()
assert changed==['runtime/switch/source/lift_audio_sw2.c'],changed
src=(r/changed[0]).read_text()
assert '#define DEVICE_BUFFERS 4u' in src and '#define DEVICE_BYTES 4096u' in src
for name in ['lift_audio_core.h','lift_audio_core.c','lift_audio3d.cpp','lift_audio3d_upstream.inc','lift_audio_diag.h','lift_audio_diag.c']:
 base=subprocess.check_output(['git','-C',str(r),'show','b68c1e18:runtime/switch/source/'+name]);assert base==(r/'runtime/switch/source'/name).read_bytes()
report=dict(base='b68c1e180e15ae4879526ad1be4fdac1b6777695',physical=m['identity'],telemetry_sha256=m['sha256'],
 overlap_no_underruns_batches=[x['batch'] for x in overlap],single_audio3d_underrun_batches=[x['batch'] for x in only3d],
 cause_fixed='Concatenated per-port streams create waveform discontinuity and shared backpressure during overlap.',
 open_issue='The 116 underruns while Audio3d is alone are separate; source cadence versus worker scheduling cannot be distinguished by schema1.',
 scope='Per-port 16-grain queues, same device buffers and rebuffer threshold, 32-bit accumulation and final S16 saturation, per-port release tickets for drain.',
 reference=dict(upstream='/home/icasula/e3-t5-f952-20261123/upstream/src/core/libraries/audio/',audioout_lines=[161,202,568,579],sdl_lines=[58,75,274,295],sdl_contract='https://wiki.libsdl.org/SDL3/SDL_OpenAudioDevice'),
 tests=json.loads((o/'results.json').read_text()),switch=json.loads((o/'switch/switch-objects.json').read_text()),physical_candidate_tested=False)
(o/'delivery.json').write_text(json.dumps(report,indent=2)+chr(10));print('T681_SCOPE_PHYSICAL_CONTRAST_SWITCH_AND_TEST_AUDIT_PASS')
