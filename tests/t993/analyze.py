"""Rebuild T993 diagnostic attribution from unchanged Thor captures; no selection."""
import bisect,collections,hashlib,importlib.util,json,re,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t993')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def loadmodule(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def fields(l):return dict(re.findall(r'(\w+)=([^\s]+)',l))
def stat(p):
 s=p.read_text();v=s[s.rindex(')')+2:].split();return dict(tid=int(s.split()[0]),user=int(v[11]),system=int(v[12]),lifetime=int(v[19]))
def samples(p):
 for b in p.read_text().split('sample:\n')[1:]:
  yield dict(tid=int(re.search(r'^  thread_id: (\d+)',b,re.M)[1]),time=int(re.search(r'^  time: (\d+)',b,re.M)[1]),symbols=re.findall(r'^\s+symbol: (.*)$',b,re.M),address=int(re.search(r'^  vaddr_in_file: (\w+)',b,re.M)[1],16))
def category(syms):
 # Exclusive, conservative precedence. Outer wrappers containing runtime are not observer.
 if any(s=='__wrap_me1_diag_block' or s=='perturb' or s.startswith(('t886_','t899_')) for s in syms):return 'observer_confirmed'
 if syms and syms[0] in ['__wrap_hle_dispatch_frame','__wrap_pthread_mutex_lock','__wrap_pthread_mutex_unlock']:return 'observer_confirmed'
 if any('pthread_' in s or s.startswith(('sync_notify','service_lock','hle_service_wait','__lll_lock','lift_cond_')) for s in syms):return 'synchronization_confirmed'
 if any(s.startswith(('lift_spin_yield','lift_quota_tick')) for s in syms):return 'polling_helper_confirmed'
 if any(s.startswith(('fios_','lift_fast_mem','lift_fast_str','me1_math_','me1_gnm_','lift_pm4_','ooz_')) for s in syms):return 'useful_host_path_evidence'
 if any(s.startswith(('_recomp_','recomp_lookup_','host_shim_')) for s in syms):return 'dispatch_unresolved_useful_vs_polling'
 return 'other_unresolved'

def analyze():
 plan=json.loads((W/'plan.json').read_text())
 for p,h in plan['pins'].items():assert sha(Path(p))==h,p
 fin=loadmodule('t993_finalize','/home/icasula/e2-t897-equivalence/tests/t899/finalize.py')
 eq=loadmodule('t993_eq','/home/icasula/e2-t897-equivalence/tests/t886/equivalence.py')
 rows=[]
 for name,variant in plan['runs']:
  C=W/name;D=C/'device';text=(D/'startup.log').read_text();lines=text.splitlines()
  result=json.loads((C/'result.json').read_text());assert result['complete'] and result['sealed'] and not result['faults'] and result['returncode']=='143' and result['stop_reason']=='intentional_after_seal'
  marks=[fields(l) for l in lines if l.startswith('T976_BOUNDARY ')];main=[fields(l) for l in lines if l.startswith('T886_MAIN_PROGRESS ')]
  assert [m['flip'] for m in marks]==['30','150'];assert [m['flip'] for m in main]==['30','150']
  tid=int(marks[0]['tid']);assert all(int(m['tid'])==tid for m in marks+main)
  assert marks[0]['lifetime']==marks[1]['lifetime'];assert int((D/'guest.pid').read_text())==tid
  for f,m in zip([30,150],marks):
   st=stat(D/f'boundary{f}.main.stat');assert st['tid']==tid and st['lifetime']==int(m['lifetime']);assert m['rusage_rc']=='0'
  lo,hi=[int(m['wall_ns']) for m in marks]
  delta=lambda k,scale=1:(int(marks[1][k])-int(marks[0][k]))/scale
  flips=[fields(l) for l in lines if l.startswith('T886_FLIP ')];fm=[next(m for m in flips if m['id']==str(f)) for f in [30,150]]
  counters={k:int(fm[1][k])-int(fm[0][k]) for k in ['main_calls','fast','submits','pads']}
  nm=W/('control-nm.txt' if variant=='A' else 'candidate-nm.txt');funcs=[]
  for l in nm.read_text().splitlines():
   v=l.split(None,2)
   if len(v)==3 and v[1]=='T':funcs.append((int(v[0],16),v[2]))
  addrs=[x[0] for x in funcs]
  allsamples=list(samples(C/'samples.txt'));selected=[s for s in allsamples if lo<=s['time']<=hi]
  recorded,lost=map(int,re.search(r'Samples recorded: (\d+). Samples lost: (\d+)',(D/'simpleperf.log').read_text()).groups());assert len(allsamples)==recorded and lost==0
  assert (D/'simpleperf.returncode').read_text().strip()=='0'
  roles=collections.defaultdict(set)
  for l in lines:
   if l.startswith('T84_ROLE '):
    f=fields(l);roles[int(f['tid'])].add((f['role'],int(f.get('slot',-999))))
  threads=[]
  ids=sorted({s['tid'] for s in selected}|{int(p.stem) for p in (D/'boundary30.tasks').glob('*.stat')})
  for t in ids:
   ss=[s for s in selected if s['tid']==t];inc=collections.Counter();own=collections.Counter();cats=collections.Counter();guest=collections.Counter()
   for s in ss:
    syms=s['symbols'];inc.update(set(syms));own.update(syms[:1]);cats[category(syms)]+=1
    if s['address']<0x10000000:
     i=bisect.bisect_right(addrs,s['address'])-1
     if i>=0 and funcs[i][1].startswith('_fn_'):guest[funcs[i][1]]+=1
   assert sum(cats.values())==len(ss)
   accounting=None
   try:
    a,b=[stat(D/f'boundary{f}.tasks/{t}.stat') for f in [30,150]]
    assert a['tid']==b['tid']==t and a['lifetime']==b['lifetime']
    accounting=dict(user_seconds=(b['user']-a['user'])/100,kernel_seconds=(b['system']-a['system'])/100,lifetime=a['lifetime'],scope='External sequential task snapshots; delayed/quantized, not exact boundary CPU')
   except (OSError,ValueError,AssertionError):pass
   threads.append(dict(tid=t,principal=t==tid,roles=sorted(roles[t]),samples=len(ss),exclusive_category_samples=dict(cats),inclusive_functions=inc.most_common(50),self_functions=own.most_common(30),guest_self_functions=guest.most_common(20),accounting=accounting))
  if not (D/'capture.json').exists():
   shutil.copyfile(D/'startup.log',D/'qemu.log');fin.finalize(D)
  row=dict(run=name,variant=variant,gate=True,boundaries=marks,cpu_seconds=delta('cpu_ns',1e9),process_cpu_seconds=delta('process_ns',1e9),user_seconds=delta('user_us',1e6),kernel_seconds=delta('kernel_us',1e6),wall_seconds=delta('wall_ns',1e9),blocks=int(main[1]['blocks'])-int(main[0]['blocks']),async_flip_counters=counters,samples_total=recorded,samples_lost=lost,samples_within_boundaries=len(selected),principal_samples=sum(s['tid']==tid for s in selected),sample_begin_lag_seconds=(min(s['time'] for s in selected)-lo)/1e9,sample_end_gap_seconds=(hi-max(s['time'] for s in selected))/1e9,threads=threads)
  save(C/'attribution.json',row);rows.append(row)
 signatures=[]
 for a,b in [('p01A','p01B'),('p02B','p02A')]:
  v=eq.compare(W/a/'device',W/b/'device');save(W/f'equivalence-{a}-{b}.json',v);signatures.append(v['status'])
 summary=dict(task='T993',diagnostic_only=True,identical_work_certified=False,selection=False,profiles=rows,strict_signatures=signatures,limits=['All CPU clocks are original T976 exact boundary records; profiler does not define measurement limits.','Samples filtered to original wall timestamps 30/150; start attach lag and incomplete unwinding remain, no extrapolation to full interval.','Inclusive function counts overlap; only exclusive categories partition samples. Categories are conservative evidence, not total useful/polling CPU.','Guest assembly callchains often end at indirect dispatch; exact predicate/guest caller behind surplus dispatch is unavailable.','Per-thread proc CPU is delayed, 100Hz and unavailable for threads exiting between snapshots.','Async flip fast counter is global fast-HLE calls, NOT spin ticks or principal-only work.','Restricted kernel symbols remain restricted. No runtime/observer changes; no root, security changes, optimization, NRO, or game-gain claim.'])
 save(W/'analysis.json',summary)
 for r in rows:
  p=next(t for t in r['threads'] if t['principal']);print(r['run'],{k:r[k] for k in ['cpu_seconds','process_cpu_seconds','blocks','principal_samples','sample_begin_lag_seconds']},p['exclusive_category_samples'])
 print('signatures',signatures)
if __name__=='__main__':analyze()
