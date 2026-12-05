"""T3587 descriptive short-window F1/F4; retains sticky-error exclusions explicitly."""
import json,hashlib,importlib.util,re
from pathlib import Path
R=Path('V:/masseffect/me1-sw2')if Path('V:/').exists()else Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3587';O.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
s=importlib.util.spec_from_file_location('existing',W/'scripts/t2677/extract.py');reader=importlib.util.module_from_spec(s);s.loader.exec_module(reader)
runs=[x for x in load(R/'out/t3581/runs.json')if x['variant']in ['F4','F1']];manifest=load(R/'out/t3581/manifest.sha256.json');result={}
fields=['cpu_main_ms','cpu_cp_ms','gpu_wait_ms','spin_wait_ms','sleep_wait_ms','game_cpu_ms']
def metrics(ints):
 n=sum(i['publications']for i in ints);ms=sum(i['duration_ms']for i in ints)
 return dict(publications=n,seconds=ms/1000,wall_ms_per_publication=ms/n if n else None,**{k+'_per_publication':sum(i[k]for i in ints)/n if n else None for k in fields})
for run in runs:
 p=Path(run['local'])if Path('V:/').exists()else R/run['local'].replace('\\','/').split('/me1-sw2/')[1]
 entries=[e for e in manifest['files']if e['local'].replace('\\','/').endswith('/'+run['run']+'/'+e['local'].replace('\\','/').split('/')[-1])and '/trees/'+('1'if run['variant']=='F4'else'3')+'/'in e['local'].replace('\\','/')]
 assert len(entries)==21
 for e in entries:
  f=p/e['local'].replace('\\','/').split('/')[-1];assert f.stat().st_size==e['bytes']and sha(f)==e['sha256']
 anchor=reader.marker_anchor(p);mark=anchor['tick_ms'];rows={};identities=set()
 for line in (p/'t8-telemetry.log').read_text().splitlines():
  if 'SAMPLER seq='not in line:continue
  f=dict(re.findall(r'(\w+)=([^ ]+)',line));f['sample_tick']=int(re.search(r' tick=(\d+) SAMPLER',line)[1]);identities.add((f['build'],f['run']));seq=int(f['seq']);assert seq not in rows or rows[seq]==f;rows[seq]=f
 assert identities=={(run['build'],run['run'])};rows=sorted(rows.values(),key=lambda x:x['sample_tick']);windows=[]
 for lo_s,hi_s in [(35,55),(55,70)]:
  lo=mark+lo_s*1000;hi=mark+hi_s*1000;ints=[];edges=[];rejected=[]
  for a,b in zip(rows,rows[1:]):
   ta,tb=a['sample_tick'],b['sample_tick']
   if not(ta<hi and tb>lo):continue
   n=int(b['frames'])-int(a['frames']);dt=tb-ta
   if not(lo<=ta<tb<=hi):
    edges.append(dict(first_seq=int(a['seq']),last_seq=int(b['seq']),relative_start_s=(ta-mark)/1000,relative_end_s=(tb-mark)/1000,overlap_ms=max(0,min(hi,tb)-max(lo,ta)),whole_interval_publications=n,reason='No per-publication timestamps; cannot assign a fraction of this counter delta'))
    continue
   reasons=[]
   if n<=0 or int(b['seq'])!=int(a['seq'])+1 or not 0<dt<=7000:reasons.append('counter/sequence/cadence')
   if any(int(r[k])!=v for r in (a,b)for k,v in [('clk_cpu_mhz',998),('clk_gpu_mhz',1007),('clk_emc_mhz',3200)]):reasons.append('clocks')
   if any(int(r.get(k,0))for r in (a,b)for k in ['snapshot_busy','snapshot_error','final']):reasons.append('snapshot/final')
   item=dict(first_seq=int(a['seq']),last_seq=int(b['seq']),relative_start_s=(ta-mark)/1000,relative_end_s=(tb-mark)/1000,publications=n,duration_ms=dt,errno=[int(a.get('errno',0)),int(b.get('errno',0))],**{k:int(b[k])for k in fields})
   if reasons:rejected.append(dict(interval=item,reasons=reasons));continue
   ints.append(item)
  windows.append(dict(window_seconds=[lo_s,hi_s],intervals=ints,boundaries_discarded=edges,rejected=rejected,metrics=metrics(ints),strict_eligible=bool(ints)and not rejected and not any(any(i['errno'])for i in ints),coverage_percent=100*sum(i['duration_ms']for i in ints)/((hi_s-lo_s)*1000)))
 result[run['variant']]=dict(identity=run,anchor=anchor,verified_files=21,verified_originals=entries,orientative=run['variant']=='F1',windows=windows,aggregate=metrics([i for w in windows for i in w['intervals']]),recovered_counter_delta=int(rows[-1]['frames'])-int(rows[0]['frames']),strict_existing_reader=reader.analyze(dict(run_dir=str(p),diagnostic='off'))['reasons'])
def delta(a,b):
 av=a['wall_ms_per_publication'];bv=b['wall_ms_per_publication'];return dict(F1_minus_F4_ms=bv-av if av is not None and bv is not None else None,F1_variation_percent=100*(bv-av)/av if av and bv is not None else None)
comparison=dict(windows=[dict(window_seconds=a['window_seconds'],F4=a['metrics'],F1_orientative=b['metrics'],variation=delta(a['metrics'],b['metrics']))for a,b in zip(result['F4']['windows'],result['F1']['windows'])],aggregate=dict(F4=result['F4']['aggregate'],F1_orientative=result['F1']['aggregate'],variation=delta(result['F4']['aggregate'],result['F1']['aggregate'])))
out=dict(task='T3587',sessions=result,comparison=comparison,method='Existing T2677 marker and SAMPLER gates, shortened requested windows; full adjacent counter intervals only. For descriptive F1 only, sticky errno is retained but does not suppress numbers; strict eligibility remains false.',limits=['All F1 results orientative: persistent errno16 and unaccredited scene/camera equivalence prevent performance proof.','Same window rule, different retained interval endpoints/coverage; aggregate is comparable only descriptively, not identical elapsed exposure.','Completed lift_vc_present publications, not guest frames or FPS; no allocation of all 411 recovered publications to requested windows.','No interpolation or prorating edge counter deltas. CPU and wait counters belong to ending SAMPLER interval and are divided by its completed publications.','gpu_wait_ms sums instrumented VBLANK/SUBMIT_FLIP/EQUEUE_FLIP/finish waits; spin/sleep are instrumented waits. Zero does not establish no blocking, and these fields are not a complete principal/CP waits decomposition.','User ended F1 at +70s; no interruption investigation.'],reader_sha256=sha(W/'scripts/t2677/extract.py'))
(O/'comparison.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(comparison))
