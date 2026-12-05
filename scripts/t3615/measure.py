"""Bounded isolated TORRE clean compilation census; never alters delivery inputs."""
import os,json,subprocess,shlex,time,hashlib,tarfile,io,concurrent.futures,datetime,shutil,re,threading,signal
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3615';B=Path('/tmp/me1-build/t3615');S=B/'source';G=['git','--git-dir='+str(R/'.git')];O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
start=time.monotonic();deadline=start+3000 # reserve preparation already spent within one-hour task
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
def run(c,**kw):return subprocess.check_output(c,**kw)
c=run(G+['rev-parse','refs/heads/entrega/3615-clean-build-timing'],text=True).strip();# isolated snapshot may be overwritten after preparation-only failure
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
selection=json.loads((R/'out/t3606/CONTROL/link-selection.json').read_text());dump('selection-input.json',selection)
# No corpus regeneration: only tracked source/support roots are extracted.
roots=['runtime','renderer','scripts/t1987','third_party'];tracked=run(G+['ls-tree','--name-only',c],text=True).splitlines();roots=[p for p in roots if p.split('/')[0] in tracked]
with tarfile.open(fileobj=io.BytesIO(run(G+['archive',c]+roots))) as t:t.extractall(S,filter='data')
units={};legacy=json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text())
for u in legacy['units']:
 cmd=shlex.split(u['command']) if isinstance(u['command'],str) else u['command'];units[u['unit']]=dict(name=u['unit'],group=u['group'],command=cmd,template='T1958 replay',mapping={})
# Current selected runtime and changed archive command receipts supersede old recipes.
receipts=[]
for path in selection['selected']['switch']:
 p=Path(path)
 if p.suffix=='.o' and Path(str(p)+'.receipt.json').exists():receipts.append(Path(str(p)+'.receipt.json'))
for row in selection.get('objects',[]):
 if row.get('receipt'):receipts.append(Path(row['receipt']))
for p in (R/'out/t3602/objects').glob('*.receipt.json'):receipts.append(p)
for rp in receipts:
 try:d=json.loads(rp.read_text());src=d['sources'][0];assert 'git_path' in src;name=d.get('object',{}).get('name') or Path(d['command'][d['command'].index('-o')+1]).name
 except (KeyError,ValueError,TypeError,AssertionError):continue
 mapping={x['local_path']:str(S/x['git_path']) for x in d['sources']+d['headers'] if x.get('origin')=='git' and x['repo'].rstrip('/')==str(R)}
 units[name]=dict(name=name,group='renderer' if src['git_path'].startswith('renderer/') else 'runtime',command=d['command'],template=str(rp),mapping=mapping)
# Normalize known project roots, preserving external dependency and SDK flags.
plans=[]
for i,u in enumerate(units.values()):
 cmd=u['command'];obj=B/'objects'/u['name'];obj.parent.mkdir(exist_ok=True);dep=obj.with_suffix('.d');oldsrc=cmd[cmd.index('-c')+1] if '-c'in cmd else '';maps=dict(u.pop('mapping'));rootsmap={}
 for a,b in maps.items():
  gp=str(Path(b).relative_to(S));rootsmap[a[:-len(gp)].rstrip('/')]=str(S)
 rootsmap['/tmp/me1-build/t1958/final-src']=str(S)
 # Root replacement only for project inputs; exact header overlays remain exact.
 new=[]
 for x in cmd:
  for a,b in sorted(rootsmap.items(),key=lambda z:-len(z[0])):x=x.replace(a,b)
  for a,b in sorted(maps.items(),key=lambda z:-len(z[0])):x=x.replace(a,b)
  new.append(x)
 cmd=new
 if not Path(cmd[0]).is_absolute():cmd[0]='/opt/devkitpro/devkitA64/bin/'+cmd[0]
 if '-o' not in cmd or '-c' not in cmd:continue
 cmd[cmd.index('-o')+1]=str(obj)
 if '-MF'in cmd:cmd[cmd.index('-MF')+1]=str(dep)
 else:cmd+=['-MD','-MF',str(dep)]
 src=Path(cmd[cmd.index('-c')+1]);u.update(command=cmd,source=str(src),source_exists=src.exists(),source_sha256=sha(src) if src.exists() else None,object=str(obj),depfile=str(dep),source_scope='integration' if src.is_relative_to(S) else 'external_retained')
 plans.append(u)
# Include overlay aliases and new auxiliary recipes while preserving exact commands.
dump('plan.json',dict(commit=c,units=plans,jobs=4,corpus='untouched; generated guest corpus excluded',limit_s=3000,preparation_s=time.monotonic()-start,host=run(['hostname'],text=True).strip(),nproc=os.cpu_count(),configuration='Existing receipt options retained per unit; heterogeneous flags recorded, not claimed common configuration'))
prep=time.monotonic()-start;compile_start=time.monotonic();lock=threading.Lock();results=[];loads=[];stop=False

def sample():
 while not stop:
  loads.append(dict(elapsed_s=time.monotonic()-start,loadavg=os.getloadavg(),meminfo=Path('/proc/meminfo').read_text().splitlines()[:3],cpu=Path('/proc/stat').read_text().splitlines()[0]));time.sleep(2)
threading.Thread(target=sample,daemon=True).start()
def worker(u):
 t=time.monotonic();res=dict(name=u['name'],group=u['group'],source=u['source'],source_scope=u['source_scope'],start_s=t-start)
 if t>=deadline:res.update(status='DEADLINE_NOT_STARTED',duration_s=0);return res
 if not u['source_exists']:res.update(status='MISSING_SOURCE',duration_s=0,error=u['source']);return res
 try:
  p=subprocess.Popen(u['command'],cwd=S,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
  try:log,_=p.communicate(timeout=max(1,deadline-time.monotonic()))
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);log,_=p.communicate();res['deadline']=True
  (O/(u['name']+'.log')).write_bytes(log);res.update(status='PASS' if p.returncode==0 else 'COMPILE_FAILED',rc=p.returncode,duration_s=time.monotonic()-t,error=log.decode(errors='replace')[-6000:] if p.returncode else '')
  if p.returncode==0:
   res['object_sha256']=sha(u['object']);out=O/'objects'/u['name'];out.parent.mkdir(exist_ok=True);shutil.copyfile(u['object'],out)
  # Record compiler-discovered dependency identities against fixed source snapshot.
  dp=Path(u['depfile'])
  if dp.exists():
   headers=[]
   for s in dp.read_text().replace('\\\n',' ').split(':',1)[1].split():
    p=Path(s)
    if p.is_file():headers.append(dict(path=s,sha256=sha(p),scope='integration' if p.is_relative_to(S) else 'external_or_sdk'))
   res['dependencies']=headers
 except Exception as e:res.update(status='EXCEPTION',duration_s=time.monotonic()-t,error=repr(e))
 res['source_unchanged']=sha(u['source'])==u['source_sha256'];return res
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for res in pool.map(worker,plans):
  results.append(res);dump('progress.json',dict(completed=len(results),total=len(plans),elapsed_s=time.monotonic()-start));print(res['status'],res['name'],round(res['duration_s'],2),flush=True)
stop=True;elapsed=time.monotonic()-compile_start;dump('results.json',results);dump('load.json',loads)
blocked=[dict(name=x['name'],source=x['source'],status=x['status'],error=x.get('error')) for x in results if x['status']!='PASS'];dump('blockers.json',blocked)
dump('summary.json',dict(task='T3615',commit=c,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),preparation_s=prep,compilation_wall_s=elapsed,total_s=time.monotonic()-start,jobs=4,counts={s:sum(x['status']==s for x in results) for s in set(x['status'] for x in results)},compiler_process_s=sum(x['duration_s'] for x in results),link_s=None,link_status='NOT_ATTEMPTED: clean compilation has blockers or selection coverage requires reconciliation',full_build=False,coverage='253-unit T1958 baseline plus current selected receipts; excludes corpus, retains external vendor sources and SDK. Not a complete reproducible NRO.',receipt_scope='Measurement evidence with fixed integration snapshot, compiler commands, source and depfile SHA; not delivery provenance wrapper receipts.'))
print('DONE',json.loads((O/'summary.json').read_text()),flush=True)
