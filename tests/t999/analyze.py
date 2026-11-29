"""Offline diagnostic ranking, acquisition validation and perturbation; no performance selection."""
import csv,collections,hashlib,importlib.util,json,re,shutil,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t999')
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def fields(s):return dict(re.findall(r'(\w+)=([^\s]+)',s))
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def ranking(rows,kind,keys):
 c=collections.Counter()
 for r in rows:
  if r['kind']==str(kind):c[tuple(r[k] for k in keys)]+=int(r['samples'])
 return [dict(zip(keys,k),samples=v) for k,v in c.most_common()]
def main():
 old=module('t993',R/'tests/t993/analyze.py');fin=module('finalize','/home/icasula/e2-t897-equivalence/tests/t899/finalize.py');eq=module('equivalence','/home/icasula/e2-t897-equivalence/tests/t886/equivalence.py')
 result=[]
 for run,v in [('p01A','A'),('p01B','B')]:
  C=W/run;D=C/'device';text=(D/'startup.log').read_text();r=json.loads((C/'result.json').read_text());assert r['complete'] and r['sealed'] and not r['faults'] and r['returncode']=='143'
  b=[fields(l) for l in text.splitlines() if l.startswith('T976_BOUNDARY ')];m=[fields(l) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')];assert [x['flip'] for x in b]==['30','150']
  tid=int(b[0]['tid']);assert all(int(x['tid'])==tid for x in b+m);assert b[0]['lifetime']==b[1]['lifetime'];assert int((D/'guest.pid').read_text())==tid
  for f,x in zip([30,150],b):
   st=old.stat(D/f'boundary{f}.main.stat');assert st['tid']==tid and str(st['lifetime'])==x['lifetime'];assert x['rusage_rc']=='0'
  counts=fields(next(l for l in text.splitlines() if l.startswith('T999_SAMPLE ')));assert counts['dropped']=='0'
  blocks=int(m[1]['blocks'])-int(m[0]['blocks']);assert blocks==int(counts['blocks'])
  rows=list(csv.DictReader((D/'t999.tsv').open(),delimiter='\t'))
  assert sum(int(r['samples']) for r in rows if r['kind']=='0')==blocks//256
  assert sum(int(r['samples']) for r in rows if r['kind']=='1')==int(counts['hle'])//64
  delta=lambda k,s=1:(int(b[1][k])-int(b[0][k]))/s
  ss=list(old.samples(C/'samples.txt'));recorded,lost=map(int,re.search(r'Samples recorded: (\d+). Samples lost: (\d+)',(D/'simpleperf.log').read_text()).groups());assert len(ss)==recorded and lost==0
  lo,hi=[int(x['wall_ns']) for x in b];selected=[s for s in ss if lo<=s['time']<=hi and s['tid']==tid]
  cats=collections.Counter();own=collections.Counter()
  for s in selected:
   syms=s['symbols'];own.update(syms[:1]);cat=old.category(syms)
   if any(x.startswith('t999_') or x in ['add','t999_parent_hle'] for x in syms[:1]):cat='new_diagnostic_observer_self'
   cats[cat]+=1
  q=dict(run=run,variant=v,gate=True,tid=tid,lifetime=b[0]['lifetime'],blocks=blocks,main_cpu_seconds=delta('cpu_ns',1e9),user_seconds=delta('user_us',1e6),kernel_seconds=delta('kernel_us',1e6),process_cpu_seconds=delta('process_ns',1e9),wall_seconds=delta('wall_ns',1e9),sampling=counts,block_ranking=ranking(rows,0,['pc']),block_latest_HLE_ranking=ranking(rows,0,['pc','hle','gret','result']),completed_HLE_ranking=ranking(rows,1,['hle','gret','result']),samples=recorded,lost=lost,principal_samples=len(selected),exclusive_categories=dict(cats),self_functions=own.most_common(40))
  save(C/'analysis.json',q);result.append(q)
  shutil.copyfile(D/'startup.log',D/'qemu.log');fin.finalize(D)
 signature=eq.compare(W/'p01A/device',W/'p01B/device');save(W/'equivalence.json',signature)
 prior=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t993/analysis.json').read_text())['profiles'];pert=[]
 for r in result:
  refs=[x for x in prior if x['variant']==r['variant']]
  pert.append(dict(variant=r['variant'],main_cpu_ratio_to_each_T993=[r['main_cpu_seconds']/x['cpu_seconds'] for x in refs],block_ratio_to_each_T993=[r['blocks']/x['blocks'] for x in refs],interpretation='Descriptive perturbation/confounding only: changed capture hot path, sampling, timing and workload progression. Not an isolated overhead estimate or game gain.'))
 a,b=result;ca={r['pc']:r['samples'] for r in a['block_ranking']};cb={r['pc']:r['samples'] for r in b['block_ranking']};delta=sum(cb.values())-sum(ca.values());topdelta=sum(cb.get(x,0)-ca.get(x,0) for x in ['736500','1619f30'])
 summary=dict(task='T999',selection=False,game_gain_claim=False,profiles=result,strict_signature=signature['status'],perturbation=pert,block_ratio=b['blocks']/a['blocks'],top_two_fraction_of_sampled_block_excess=topdelta/delta,interpretation=[
 '0x736500: virtual-dispatch thunk ([rdi+0x4a8]->vtable+0x10), no predicate or useful/polling distinction by itself.',
 '0x1619f30: buffered-reader routine; contains memcpy, sceFiosFHPreadSync at guest return 0x161a051, counters b0/b4/b8/bc and error paths. Do not label the whole function as polling.',
 'Latest completed HLE is temporal context, not the HLE responsible for every later block. The new samples locate dominant dispatch/read activity but do not certify useful bytes advanced.',
 'Confirmed polling helper CPU remains separate in simpleperf categories; useful host paths are conservative evidence. Unresolved dispatch remains unresolved.',
 ],concrete_missing_dependency='The dominant bridge can repeatedly indirect-dispatch after an unchanged last HLE. FAST_HLE=1 can bypass hle_dispatch_frame entirely. Existing block hook supplies only target PC, not object identity, resolved virtual target at 0x736500, buffer-counter deltas at 0x1619f30 or fast-HLE result. Causal useful-vs-polling separation requires a verified guest-register/state snapshot or enter/leave hook on fast trampoline; disabling FAST_HLE would change the requested control policy.',limits=['One instrumented diagnostic A/B pair; never a gain measurement.','Systematic strides 256/64 can alias periodic loops. Principal only; workers are profiled by unchanged simpleperf.','Table dump occurs after boundary150 CPU timestamp; zero overflow verified.','Original capture guard removed from ordinary blocks in both variants; retained at capture events and boundaries. Existing T84 passive observer retained byte-for-byte except symbol rename.','Profiler attach lag and kernel symbol restrictions unchanged; no root/security changes.'])
 save(W/'analysis.json',summary);print({k:summary[k] for k in ['strict_signature','block_ratio','top_two_fraction_of_sampled_block_excess']});print('perturbation',pert)
if __name__=='__main__':main()
