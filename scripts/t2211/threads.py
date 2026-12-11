"""Expand T2205 windows without treating top-4 absence as zero or slot as TID.
python scripts/t2211/threads.py ROOT
"""
from pathlib import Path
import argparse,json,re,csv,hashlib,collections
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
 out=[]
 for n,l in enumerate(p.read_text(errors='replace').splitlines(),1):
  if ' SAMPLER ' not in l:continue
  d={}
  # First tick belongs to SAMPLER; the trailing T63 payload repeats tick/seq.
  for k,v in re.findall(r'(\w+)=([^\s]*)',l):d.setdefault(k,v)
  d['line']=n;out.append(d)
 return out
p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args();root=a.root
prior=root/'out/t2205-physical/analysis.json'
assert sha(prior)=='1cc4d3d76c8d1c2c9e2a3374687538bd84a4d08b453f732de7107283071e3995','sealed T2205 changed'
base=json.loads(prior.read_text());windows=[w for w in base['windows'] if w['label'].startswith(('F1','F2'))]
rows=[];evidence={};audio=[];main_waits=[]
def fields(l):
 d={}
 for k,v in re.findall(r'(\w+)=([^\s]*)',l):d.setdefault(k,v)
 return d
for build in ['F1','F2']:
 d=root/('out/t2197-'+build.lower());samples=read(d/'t8-telemetry.log');events=[]
 for n,l in enumerate((d/'terminal.log').read_text().splitlines(),1):
  x=fields(l);x['line']=n
  if x.get('event') in ['guest_main_enter','worker_return','scePthreadExit','heartbeat','sink_open']:events.append(x)
 principal=next(x for x in events if x['event']=='guest_main_enter')
 history=[dict(tid=x['tid'],slot=x['slot'],generation=x['generation'],event=x['event'],ns=x['ns'],guest_entry=x.get('b') if x['event']=='worker_return' else None,line=x['line']) for x in events if x['event'] not in ['heartbeat','sink_open']]
 evidence[build]=dict(terminal_history=history,principal_tid=principal['tid'],gnm_guest=dict(status='NO_MEDIDO_NOT_IDENTIFIED',tid=None,slot=None,reason='No GNM caller event or PC sample. Thor slot15 is not transferred; terminal worker_return proves that historical generation returned before final windows.'),telemetry_scope='top4 CPU slots only; role CPU has no TID/validity; terminal records lifecycle subset, not complete inventory')
 for w in [w for w in windows if w['label'].startswith(build)]:
  lo,hi=w['seq'];ss=[r for r in samples if lo<int(r['seq'])<=hi];frames=w['frames'];secs=w['seconds'];tops=[{int(k):int(v) for k,v in re.findall(r't(\d+):(\d+)ms',r['cpu_top'])} for r in ss]
  def row(role,slot=None,tid=None,fn=None):
   return dict(build=build,seq=str(w['seq']),role=role,slot=slot,tid=tid,guest_entry=fn,seconds=secs,frames=frames,cpu_ms_frame=None,cpu_busy_percent=None,observed_slot_cpu_ms_frame=None,observed_slot_busy_percent=None,coverage_samples=0,total_samples=len(ss),status='no medido',futex_wait_ms=None,queue_wait_ms=None,fence_wait_ms=None,other_wait_ms=None,wait_calls=None)
  for role,key,tid,fn in [('principal','cpu_main_ms',principal['tid'],'0x80'),('renderer_CP','cpu_cp_ms',None,None),('pending_ops','cpu_pend_ms',None,None)]:
   z=row(role,tid=tid,fn=fn);ms=sum(int(r[key]) for r in ss)
   z.update(cpu_ms_frame=ms/frames,cpu_busy_percent=ms/(secs*10),coverage_samples=len(ss),status='measured role CPU; TID not logged' if tid is None else 'measured main CPU; no per-read validity')
   if role=='principal' and any(int(r[key])==0 for r in ss):z.update(cpu_ms_frame=None,cpu_busy_percent=None,status='no medido: zero CPU reads lack validity')
   rows.append(z)
  for slot in range(48):
   z=row('guest_slot_inventory_capacity',slot=slot);present=sum(slot in t for t in tops);ms=sum(t.get(slot,0) for t in tops)
   if present:z.update(observed_slot_cpu_ms_frame=ms/frames,observed_slot_busy_percent=ms/(secs*10),coverage_samples=present,status='observed slot CPU; generation/TID unaccredited; censored when absent' if present<len(ss) else 'complete slot CPU samples; per-thread generation/TID unaccredited')
   rows.append(z)
  rows.append(row('guest_GNM_emitter_NOT_IDENTIFIED'))
  for role in ['heartbeat','SAMPLER','input','aux','other_native_threads_unknown_inventory']:
   z=row(role)
   if role=='heartbeat':z['tid']=next(x['tid'] for x in events if x['event']=='heartbeat')
   rows.append(z)
  waits={k:sum(int(r[k]) for r in ss) for k in ['gpu_wait_ms','spin_wait_ms','sleep_wait_ms']}
  main_waits.append(dict(build=build,seq=w['seq'],tid=principal['tid'],scope='main-only outer wrapper scopes; nested waits collapsed; gpu_wait includes vblank/submitflip/equeueflip/finish aggregate, not fence-only',duration_ms=waits,duration_ms_per_frame={k:v/frames for k,v in waits.items()},wait_calls=None,futex_wait_ms=None,queue_wait_ms=None,fence_wait_ms=None,warning='Measured wrapper durations may include runnable CPU/spinning; not time proved blocked in kernel; never subtract CPU from elapsed to infer waits.'))
  # Audio counters get their own contained subwindow, never a full-window total.
  groups=collections.defaultdict(list)
  for l in (d/'t8-telemetry.log').read_text().splitlines():
   if ' LIFT_AUDIO_TIMING_DETAIL ' not in l:continue
   r=fields(l);ms=int(r['ms'])
   if w['tick_ms'][0]<=ms<=w['tick_ms'][1]:groups[(r['port'],r['op'],r['thread_generation'])].append(r)
  for key,rr in groups.items():
   if len(rr)<2:continue
   x,y=rr[0],rr[-1];delta={k:int(y[k])-int(x[k]) for k in ['outside_cpu_ns','body_cpu_ns','outside_wait_ns','body_wait_ns','io_lock_ns','io_lock_calls','outside_valid','body_valid','generation_changes']}
   if any(v<0 for v in delta.values()) or delta['generation_changes']:continue
   audio.append(dict(build=build,seq=w['seq'],guest_slot=18,thread_generation=key[2],tid=None,port=key[0],operation=key[1],subwindow_ms=[int(x['ms']),int(y['ms'])],deltas=delta,scope='audio partial subwindow only; body CPU, outside CPU and io-lock elapsed separate; wait coverage native_pause_sema; calls and duration kept separate'))

result=dict(task='T2211',status='CRITICAL_PATH_NOT_ACCREDITED',windows=windows,rows=rows,main_wrapper_waits=main_waits,audio_partial_subwindows=audio,identity_evidence=evidence,critical_path=None,advance_F5_evidence='Insufficient to attribute cadence to thread waits or drawing priority. No new physical trial requested.',minimum_missing_instrumentation=[
 dict(item='Identity inventory',where='me1_native_main_start/native_entry_body plus CP/pending/aux thread creation',fields='monotonic ns, TID, slot, generation, guest entry, native role; start/end/exit; never infer TID from slot'),
 dict(item='Uncensored CPU',where='lift_threads_sample_cpu/lift_thread_cpu_format',fields='all 48 active slots plus native roles; cumulative kernel CPU ticks, read Result and handle generation at same window boundaries; top4 remains optional HUD only'),
 dict(item='GNM caller witness',where='runtime/bare/gnm/gnm_driver.c:me1_gnm_dispatch and SubmitFlip',fields='bounded first/per-generation caller TID+slot+generation, command batch/flip ID; distinguish guest producer from native CP consumer'),
 dict(item='Wait/dependency edges',where='lift_mutex/cond/semaphore, guest sync queues, renderer fences',fields='per-TID begin/end ns, wait kind, object/generation, result/timeout, signaler/owner TID where known, enqueue/dequeue/batch/flip ID; separate elapsed duration, CPU and call count; track dropped records'),
 dict(item='Frame correlation',where='guest GNM enqueue -> CP dequeue/submit -> GPU timestamp completion -> present',fields='shared IDs and common monotonic clock, query availability and calibrated CPU/GPU relation; bounded trace that proves who waits on whom; no changes to priority/F5 before evidence')],limits=['48 slot rows are capacity inventory, not proof every slot is live. Unknown native inventory remains explicit.','Observed top4 slot CPU is a lower bound for slot activity, not exact per-TID CPU; absent slots are never zero.','Historical return entry identifies that returned invocation only, not current live function or GNM role.','No futex/queue/fence duration by all threads is present; main wrapper and slot18 audio subsets do not cover all waits.','Do not sum CPU of overlapping threads or nested audio/wait counters.','cpu_cp/pend can retain prior delta on failed read; per-sample validity is absent.','CPU integer-ms samples and telemetry boundary timestamps are sequential and truncated; busy percentage is a descriptive ratio, not synchronized scheduling occupancy.','Source hook locations describe current repository mechanisms; this audit does not newly certify source-to-object provenance of deployed binaries.'],reuse=dict(T2205=str(prior),sha256=sha(prior),payload_hash_verifications_repeated=False))
out=root/'out/t2211-thread-windows';out.mkdir(exist_ok=True)
(out/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
with (out/'threads.csv').open('w',newline='') as f:
 c=csv.DictWriter(f,fieldnames=list(rows[0]));c.writeheader();c.writerows(rows)
with (out/'main-waits.csv').open('w',newline='') as f:
 c=csv.DictWriter(f,fieldnames=['build','seq','tid','gpu_wrapper_ms','spin_wrapper_ms','sleep_wrapper_ms']);c.writeheader()
 for z in main_waits:c.writerow(dict(build=z['build'],seq=z['seq'],tid=z['tid'],gpu_wrapper_ms=z['duration_ms']['gpu_wait_ms'],spin_wrapper_ms=z['duration_ms']['spin_wait_ms'],sleep_wrapper_ms=z['duration_ms']['sleep_wait_ms']))
print(json.dumps(dict(rows=len(rows),audio_subwindows=len(audio),identities={k:v['principal_tid'] for k,v in evidence.items()},main_waits=main_waits),indent=2))
