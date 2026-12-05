"""T3621: repeat T3615 effective coverage at 12 jobs, no repairs/corpus regeneration."""
import collections,concurrent.futures,datetime,hashlib,io,json,os,signal,subprocess,tarfile,threading,time,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');P=R/'out/t3615';O=R/'out/t3621';B=Path('/tmp/me1-build/t3621');S=B/'source'
assert not B.exists() and not O.exists(),'new outputs required'
O.mkdir();B.mkdir(parents=True)
start=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc);deadline=time.monotonic()+max(1,(datetime.datetime(2026,12,5,15,3,tzinfo=datetime.timezone.utc)-utc).total_seconds())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
plan=read(P/'plan.json');commit=plan['commit'];g=['git','--git-dir='+str(R/'.git')]
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',commit,'runtime','renderer','scripts','third_party']))) as t:t.extractall(S,filter='data')
units={u['name']:dict(u) for u in plan['units']}
for row in read(P/'supplement.json')['results']:
 units[row['name']].update(command=row['command'],source=row['source'])
for row in read(P/'shell-support-corrected.json')['results']:
 units[row['name']].update(command=row['command'],shell=True)
# Exactly the same corrected recipes; all outputs remapped to this isolated task.
for u in units.values():
 cmd=u['command'];u['command']=cmd.replace('/tmp/me1-build/t3615',str(B)) if isinstance(cmd,str) else [x.replace('/tmp/me1-build/t3615',str(B)) for x in cmd]
 u['source']=u['source'].replace('/tmp/me1-build/t3615',str(B));u['cwd']=str(B/'shell'/u['name']) if u.get('shell') else str(S)
 Path(u['cwd']).mkdir(parents=True,exist_ok=True);(B/'objects').mkdir(exist_ok=True)
 src=Path(u['source']);src=src if src.is_absolute() else S/src
 u['resolved_source']=str(src);u['source_scope']='tree_snapshot' if src.is_relative_to(S) else 'external_retained';u['source_exists']=src.exists();u['source_sha256']=sha(src) if src.is_file() else None
 u['object']=str(B/'objects'/u['name']) if not u.get('shell') else str(Path(u['cwd'])/u['name'])
 if not u.get('shell'):assert u['command'][u['command'].index('-o')+1]==u['object']
save('plan.json',dict(source_commit=commit,units=list(units.values()),jobs=12,source_inventory=plan['commit'],prior_evidence={n:sha(P/n) for n in ['measurement.json','final-blockers.json','plan.json','supplement.json','shell-support-corrected.json']}))
corpus={p:h for p,h in read(P/'selection-input.json')['selected']['switch'].items() if '/thor/code_' in p}
assert corpus
for p,h in corpus.items():assert sha(p)==h
prep=time.monotonic()-start;loads=[];done=threading.Event()
def sample():
 while not done.is_set():
  mem={l.split(':')[0]:int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith(('MemTotal:','MemAvailable:','SwapFree:'))}
  loads.append(dict(elapsed_s=time.monotonic()-start,loadavg=os.getloadavg(),mem_kib=mem,cpu=Path('/proc/stat').read_text().splitlines()[0]));done.wait(2)
thread=threading.Thread(target=sample,daemon=True);thread.start();compile_start=time.monotonic()
def worker(u):
 st=time.monotonic();r={k:u[k] for k in ['name','group','source_scope','resolved_source','source_sha256']};r['start_s']=st-start
 if st>=deadline:return dict(r,status='DEADLINE_NOT_STARTED',duration_s=0)
 if not u.get('shell') and not u['source_exists']:return dict(r,status='MISSING_SOURCE',duration_s=0,error=u['resolved_source'])
 try:
  env=dict(os.environ);env['PATH']='/opt/devkitpro/devkitA64/bin:'+env['PATH'];cmd=['bash','-euo','pipefail','-c',u['command']] if u.get('shell') else u['command']
  p=subprocess.Popen(cmd,cwd=u['cwd'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
  try:log,_=p.communicate(timeout=max(1,deadline-time.monotonic()))
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);log,_=p.communicate();r['deadline']=True
  (O/(u['name']+'.log')).write_bytes(log);r.update(status='PASS' if p.returncode==0 else 'COMPILE_FAILED',rc=p.returncode,error=log.decode(errors='replace')[-6000:] if p.returncode else '')
  if p.returncode==0:r['object_sha256']=sha(u['object'])
  if u['source_exists']:r['source_unchanged']=sha(u['resolved_source'])==u['source_sha256']
 except Exception as e:r.update(status='EXCEPTION',error=repr(e))
 r['duration_s']=time.monotonic()-st;return r
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
 futures={pool.submit(worker,u):u for u in units.values()}
 for f in concurrent.futures.as_completed(futures):
  r=f.result();rows.append(r);save('progress.json',dict(completed=len(rows),total=len(units),elapsed_s=time.monotonic()-start));print(r['status'],r['name'],round(r['duration_s'],2),flush=True)
wall=time.monotonic()-compile_start;done.set();thread.join();save('results.json',rows);save('load.json',loads)
for p,h in corpus.items():assert sha(p)==h
save('corpus-verification.json',dict(objects=corpus,unchanged=True))
blockers=[r for r in rows if r['status']!='PASS'];save('final-blockers.json',blockers)
old=read(P/'final-blockers.json');save('blocker-comparison.json',dict(prior=[r['name'] for r in old],current=[r['name'] for r in blockers],new=sorted({r['name'] for r in blockers}-{r['name'] for r in old})))
summary=dict(task='T3621',host=subprocess.check_output(['hostname'],text=True).strip(),source_commit=commit,started_utc=utc.isoformat(),completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=12,logical_cpus=os.cpu_count(),preparation_s=prep,compilation_wall_s=wall,unit_count=len(rows),attempted=sum(r['status'] not in ['MISSING_SOURCE','DEADLINE_NOT_STARTED'] for r in rows),counts=dict(collections.Counter(r['status'] for r in rows)),source_scope_counts={s:dict(collections.Counter(r['status'] for r in rows if r['source_scope']==s)) for s in ['tree_snapshot','external_retained']},loadavg_mean=sum(r['loadavg'][0] for r in loads)/len(loads),loadavg_max=max(r['loadavg'][0] for r in loads),memory_available_min_kib=min(r['mem_kib']['MemAvailable'] for r in loads),swap_free_min_kib=min(r['mem_kib']['SwapFree'] for r in loads),corpus_unchanged=True,corpus_objects=len(corpus),link_status='NOT_ATTEMPTED',full_clean_build=False,limits=['12 worker slots, no lower parallelism cap; compiler subprocesses may internally use threads','Historical effective recipes/configurations from T3615; no repairs or corpus generation','Tree source snapshot is T3615 pinned commit, not current integration; external sources and SDK retained','Measurement objects are scratch only, not release provenance or replacement delivery inputs'])
save('measurement.json',summary);print('DONE',json.dumps(summary),flush=True)
