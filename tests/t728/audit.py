#!/usr/bin/env python3
"""Audit corrected run68, exact production wait paths and causal bank controls."""
from pathlib import Path
import re,csv,json,hashlib,collections,subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t728';out.mkdir(parents=True,exist_ok=True)
run=Path('/home/icasula/e4-ftp-20261128/nro68-build-9710f7abe59dc3df1884d396e6ac845c/5e68c58ddad85322f0317ee2f75724c7')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
csvp=run/'audio-timing-intervals.csv';assert sha(csvp)=='f3abab563a78d513a9460c81f5a2b9f4a8457cbb0fb10e53662b592b8131dd44'
rows=list(csv.DictReader(csvp.open()));assert len(rows)==128
# CSV carries the same timing operation totals onto both port/slot joins.
# Use one canonical timing row; use raw streams for empty->phase correlations.
canonical=[x for x in rows if x['port']=='0' and x['op1_calls']]
assert len(canonical)==50
ints=lambda x,k:int(x.get(k) or 0)
underruns=sum(ints(x,'audio_underrun_delta') for x in canonical);assert underruns==52
long=[{k:x[k] for k in ['batch','op1_outside_ns_delta','op3_body_ns_delta','op3_native_ns_delta','op3_body_minus_native_delta','audio_underrun_delta']} for x in canonical if ints(x,'op3_body_minus_native_delta')>100000000]
assert [x['batch'] for x in long]==['54','57']
early_underruns=sum(ints(x,'audio_underrun_delta') for x in canonical if 22<=int(x['batch'])<=31);assert early_underruns==50
events={};batches={}
for line in (run/'t8-telemetry.log').read_text().splitlines():
 d=dict(re.findall(r'([a-z0-9_]+)=([^ ]+)',line))
 if 'LIFT_AUDIO_TIMING_EVENT ' in line:events[d['seq']]=d
 if 'LIFT_AUDIO_TIMING_EVENTS ' in line:batches[d['batch']]=d
empty=[x for x in events.values() if x['kind']=='empty'];matches=collections.Counter()
for e in empty:
 t=int(e['start_ns']);found=[]
 for c in events.values():
  if c['kind']!='call':continue
  a,b,z,o=[int(c[k]) for k in ['start_ns','locked_ns','end_ns','outside_ns']]
  if a-o<=t<a:found.append('outside_op'+c['op'])
  if b<=t<=z:found.append('body_op'+c['op'])
 matches[','.join(sorted(set(found))) or 'not_retained']+=1
assert matches=={'outside_op1':7,'body_op3':1}
# Source contracts prove reachability and measurement boundaries, not physical execution.
source=r/'runtime/switch/source'
contracts={
 'outside_wall_only':('lift_audio_timing.inc','t->outside=t->start-at_last[k][p].end;'),
 'native_starts_after_io_metadata_lock':('lift_hle_io.c','lift_mutex_lock(&io_lock);copy=audio_ports[slot];lift_mutex_unlock(&io_lock);'),
 'native_measurement_is_submit_only':('lift_audio_cadence.inc','lift_audio_timing_native(slot(p),begin,end);'),
 'producer_pause_native_1ms':('lift_audio_sw2.c','me1_wait_concurrent && me1_wait_concurrent()) svcSleepThread(1000000);'),
 'main_only_wait_profile':('lift_threads.c','self->handle!=__atomic_load_n(&g_main_os_handle'),
 'guest_native_priority':('lift_threads.c','NATIVE_STACK_SIZE,0x2c,pref)'),
 'audio_worker_priority':('lift_audio_sw2.c','0x40000,0x2c,-2)'),
 'native_yield_also_pumps_pm4':('lift_threads.c','if (lift_preemptive_mode) {if(lift_pm4_resume) lift_pm4_resume();native_owner_yield();return;}'),
 'sema_blocks_on_native_condition':('lift_threads.c','int rc=lift_cond_wait_ns(cond,&sema_lock,left);'),
 'ps4_priority_metadata_only':('lift_threads.c','if(setprio)*priority=(int)rsi;'),
 'push_drains_and_submits':('lift_audio3d_upstream.inc','if (const s32 ret = DrainAssociatedPorts(port); ret < 0)'),
}
anchors={}
for key,(file,token) in contracts.items():
 data=(source/file).read_text();assert token in data,key
 anchors[key]={'file':str((source/file).relative_to(r)),'line':data[:data.index(token)].count(chr(10))+1,'sha256':sha(source/file)}
# No modifications of runtime, buffers/cadence, and no image-recovery candidate.
assert subprocess.run(['git','-C',str(r),'merge-base','--is-ancestor','474e73ff','HEAD']).returncode==1
assert not subprocess.check_output(['git','-C',str(r),'diff','7851e245','--','runtime'],text=True)
results=json.loads((out/'results.json').read_text());assert len(results)==2 and all(x['modes']==14 for x in results)
controls=[]
for arch in ['host','aarch64']:
 for mode in range(9,14):
  log=(out/arch/(str(mode)+'.log')).read_text();line=next(l for l in log.splitlines() if l.startswith('T728_CAUSAL_CONTROL'))
  controls.append(dict(arch=arch,**dict(re.findall(r'([a-z_]+)=([0-9]+)',line))))
report={'status':'PASS','base':'7851e245','run':str(run),'csv_sha256':sha(csvp),'raw_sha256':sha(run/'t8-telemetry.log'),
 'csv_note':'Timing totals duplicated on port0 and port1 join; canonical port0 only. No phase components added together.',
 'canonical_intervals':len(canonical),'underrun_delta':underruns,'b22_through_b31_underruns':early_underruns,'long_push_intervals':long,
 'retained_unique_events':len(events),'retained_empty_events':len(empty),'retained_empty_phase_matches':dict(matches),
 'event_limit':'Only eight empty events retained; cannot assign all 52 underruns or all empty transitions to phases. Event quotas/drop and five-second aggregates prevent exact episode reconstruction.',
 'source_contracts':anchors,'controls':controls,
 'conclusion':'The early 50 underruns are aggregate interval localization, not 50 retained event correlations. No physical cause or justified runtime correction established. Real IO metadata-lock wait, sleep, and CPU work can all produce body-native excess with full=mutex=0; CPU work and sleep also produce BedWrite outside excess.',
 'slot18':'No slot18 startup affinity/priority records or per-slot CPU/wait samples in downloaded logs. Native source requests priority 0x2c for guest launch; PS4 priority setters update metadata only. Audio worker also requests 0x2c; this is not evidence of starvation.',
 'outside_routes':'Guest mixing/decoding and other HLE calls, sema/condition/mutex sleeps, time/spin backoff, OS scheduling; native me1_yield may pump PM4 before its measured pause. No run68 slot18 callsite trace identifies which occurred.',
 'push_routes':'DrainAssociatedPorts, port recursive mutex, first-open path, IO metadata lock before native timing, queue manipulation/free and OS preemption. full/mutex counters describe producer ring retries only, not these locks.',
 'minimal_observable_gap':[
  'For same slot/thread identity and generation: retain previous audio-call end wall+thread CPU and next dispatch start wall+thread CPU; for Push sample at locked/end and native begin/end.',
  'Reuse svcGetInfo InfoType_ThreadTickCount/TickCountInfo_Total with rc/validity as in lift_wait_begin; CPU delta separates execution from off-CPU time, never labels off-CPU as scheduler starvation.',
  'Reuse wait-kind scopes but keyed by slot+generation, not main-only; retain cumulative explicit wait time, last wait/callsite and bracket io_lock before native submit. Explicit blocking vs runnable descheduling needs this second dimension.',
  'Emit only exceptional bounded paired samples into existing T710 events; preserve empty-event quota separately so producer outside flood cannot erase consumer-empty evidence. No new NRO or production telemetry implemented.'
 ]}
(out/'analysis.json').write_text(json.dumps(report,indent=2)+chr(10))
print('PASS corrected CSV, ten causal controls host/QEMU, source contracts; '+str(out/'analysis.json'))
