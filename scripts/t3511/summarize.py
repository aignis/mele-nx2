"""Summarize retained physical counts and qualify the host-only extrapolation."""
from pathlib import Path
import json,hashlib,statistics,shutil
R=Path('V:/masseffect/me1-sw2/out');O=R/'t3511';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
physical=[]
for base in ['t3104','t3125']:
 for p in (R/base).rglob('*.profile.json'):
  if 'collection' not in str(p):continue
  d=json.loads(p.read_text());physical.append(dict(path=str(p),sha256=sha(p),frames=d['frames'],metadata=d['metadata'],tickets=d['ticket_counts'],raw_pm4_stream_present=Path(str(p).removesuffix('.profile.json')).exists()))
b=json.loads((O/'microbank.json').read_text());m=b['median_saved_ns_per_packet'];lo,hi=b['range_saved_ns_per_packet']
for row in physical:
 row['host_only_ms_per_counter_bucket']=[dict(frame=f['frame'],packets=f['packets'],median=f['packets']*m/1e6,range=[f['packets']*lo/1e6,f['packets']*hi/1e6]) for f in row['frames']]
q=R/'t3116/test.json';tests=json.loads(q.read_text());checked=[]
for row in tests['rows']:
 if 'evidence' not in row:continue
 p=Path(row['evidence'].replace('/mnt/v/','V:/'));assert sha(p)==row['sha256'];checked.append(row['mode'])
r=dict(task='T3511',decision='PARK_NO_REPRESENTATIVE_SWITCH_COST_OR_COMPLETE_PUBLICATION_DENOMINATOR',physical=physical,microbank_sha256=sha(O/'microbank.json'),microbank_source_commit=b['source_commit'],reused_lifecycle_tests=dict(path=str(q),sha256=sha(q),verified_modes=checked,scope=tests['limits']),review=[
'Packet ctor sets TLS current, select/count/start unconditionally; destructor stop/select/resume likewise. Runtime producers check enabled/accepting, so OFF saves calls/TLS/zeroing, not SVC or mutex work.',
'capture.cpp:142 opens r0p and r0seg on admitted capture; :220 disables ticket admission at third completion before all end paths. lift_r0v3_ticket_capture reports manual request, not an accepting gate.',
'Construction-time bool alone cannot preserve activation inside a live parent packet. Activation after OFF ctor must define partial parent coverage and restore current context before child selection.',
'Closing inside a live packet must retain generation/token for cleanup; disabling the gate cannot skip already-owned pop/stop. A destructor must not reactivate an ended generation.',
'liverpool YIELD pauses parent before suspend and resumes on return; nested RESUME pauses parent, enters child, leaves even on no-yield return, resumes parent; main task.resume is bracketed by Leave/Enter and Leave.',
'Any future fast path requires a generation-aware CP context with explicit mid-flight boundary policy. Do not equate GFX_DIAG or manual-request flag with all producers accepting.'
],estimate=dict(previous='0–1 ms/publication based on unmeasured 5000 packets and 200 ns: withdrawn as unsupported',revised_switch_ms_per_publication=None,reason='No ARM/Switch OFF cost measured; physical captures retain aggregate counters but raw streams absent, no reconstructed pair of RV_FRAME endpoints and common scene-bound publication denominator.',host_only_units='packet count × paired native-host ns/packet / 1e6 = host-proxy ms/counter bucket, NOT physical ms/publication',uncertainty='15 alternating pairs quantify host spread only; differing ISA, clocks, build, TLS and memory costs unbounded for Switch; two late capture buckets do not establish representative workload or physical performance variance.',recommendation='Park T3506. Do not compile candidate; reopen only with representative endpoint-bound packet counts and ARM/Switch cost evidence.'))
(O/'estimate.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(decision=r['decision'],physical=[dict(path=x['path'],proxy=x['host_only_ms_per_counter_bucket'])for x in physical],verified_modes=checked),indent=2))
