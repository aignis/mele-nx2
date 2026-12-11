"""Freeze F2 commands, discover changed-header consumers, compile only that closure."""
from pathlib import Path
import json,subprocess,hashlib,tarfile,io,shutil,sys,concurrent.futures,datetime
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2234-trace-switch';B=Path('/tmp/me1-build/t2234');S=O/'source'
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
for p in [O,B,B/'objects']:p.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
G=['git','--git-dir='+str(R/'.git')]
head=subprocess.check_output(G+['rev-parse','e2/t2234-thread-partials'],text=True).strip()
if '--prepare' in sys.argv:
 remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/e2/t2234-thread-partials'],text=True).strip();assert remote.split()[0]==head
 with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',head,'renderer/base133','scripts/t1987']))) as t:
  for entry in t.getmembers():
   if entry.isfile():
    data=t.extractfile(entry).read();target=S/entry.name;target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():assert target.read_bytes()==data,str(target)
    else:target.write_bytes(data)
 for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
  p=S/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(S/'renderer/base133/base'/gp,p)
 alias=S/'header-overlay/src'
 compat=alias/'common/types.h';compat.parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(S/'renderer/base133/base/common/types.h',compat)
 allunits={u['unit']:u['command'] for u in read(R/'out/t1958-rebuild/replay-plan.json')['units'] if u['group']=='renderer'}
 for task in ['T2095','T2142','T2147','T2175','T2181']:
  p=W/'metadata/tasks'/task/'recipe.json'
  if p.exists():
   for u in read(p).get('units',[]):
    if u['unit'] in allunits:allunits[u['unit']]=u['command']
 # Replay commands refer to historical frozen source trees; map each source root,
 # leaving all external include paths and per-unit compiler flags unchanged.
 import re
 units=[];external=[]
 prior=read(R/'out/t2227-trace-switch/closure.json')
 for name,c in allunits.items():
  if name not in prior['affected_members']:continue
  src=c[c.index('-c')+1]
  if '/renderer/base133/' not in src:
   external.append(name)
  roots=set(re.findall(r'(?:/mnt/v/masseffect/me1-sw2/out/[^/]+/source|/tmp/me1-build/t1958/final-src)', ' '.join(c)))
  cmd=c[:]
  for root in roots:cmd=[t.replace(root,str(S)) for t in cmd]
  obj=B/'objects'/name;dep=Path(str(obj)+'.d')
  cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
  cmd[1:1]=['-DT2217_TRACE=1','-I'+str(S/'header-overlay'),'-I'+str(S/'renderer/base133/layers/01')]
  units.append(dict(unit=name,command=cmd))
 dump('recipe.json',dict(task='T2234',source_commit=head,source_repo=str(R),compile_remote=remote,units=units,external_source_units_also_scanned=external,contract_sha256=hashlib.sha256(subprocess.check_output(G+['show',head+':metadata/t2217/contract.json'])).hexdigest()))
 print('FROZEN',len(units),'scanned units;',len(external),'external',flush=True)
r=read(O/'recipe.json');assert subprocess.run(G+['merge-base','--is-ancestor',r['source_commit'],head]).returncode==0
if '--discover' in sys.argv:
 def scan(u):
  cmd=u['command'][:];cmd[cmd.index('-c')]='-M';cmd[cmd.index('-o')+1]=str(B/(u['unit']+'.deps'))
  p=subprocess.run(cmd,cwd=B,stdout=subprocess.PIPE,stderr=subprocess.PIPE);(O/(u['unit']+'.scan.log')).write_bytes(p.stderr);assert p.returncode==0,(u['unit'],p.stderr.decode()[-1500:])
  dep=Path(cmd[cmd.index('-MF')+1]);deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
  affected=[x for x in deps if x.endswith(('/t2217_trace.h','/video_core/amdgpu/liverpool.h'))]
  if u['unit'] in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o']:affected.append('direct source change')
  return dict(member=u['unit'],affected=affected,dependencies={p:sha(p) for p in deps if Path(p).is_file()})
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(scan,r['units']))
 dump('closure.json',dict(task='T2234',scanned=len(rows),external=r['external_source_units_also_scanned'],affected_members=[x['member'] for x in rows if x['affected']],inherited_full_scan=dict(path='out/t2227-trace-switch/closure.json',sha256=sha(R/'out/t2227-trace-switch/closure.json'),scanned=187),rows=rows))
 print('CLOSURE',[(x['member'],len(x['affected'])) for x in rows if x['affected']],flush=True)
if '--build' in sys.argv:
 sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
 closure=read(O/'closure.json');chosen={x['member']:x for x in closure['rows'] if x['affected']};rows=[]
 for u in r['units']:
  if u['unit'] not in chosen:continue
  cmd=u['command'];src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);dep=Path(cmd[cmd.index('-MF')+1]);before=chosen[u['unit']]['dependencies']
  assert all(sha(p)==h for p,h in before.items()),'dependency drift'
  headers=[(Path(p).relative_to(S).as_posix().replace('header-overlay/src/','renderer/base133/base/').replace('header-overlay/','renderer/base133/base/'),p) for p in before if Path(p).is_relative_to(S) and p!=str(src)]
  rec=O/(u['unit']+'.receipt.json');started=datetime.datetime.now(datetime.timezone.utc).isoformat()
  receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=cmd,source_repo=r['source_repo'],source_commit=r['source_commit'],sources=[(src.relative_to(S).as_posix(),str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S))
  (O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-2000:])
  assert all(sha(p)==h for p,h in before.items()),'dependency drift'
  assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
  target=O/u['unit'];shutil.copy2(obj,target);rows.append(dict(member=u['unit'],path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),started=started,ended=datetime.datetime.now(datetime.timezone.utc).isoformat()))
  dump('objects.json',dict(task='T2234',source_commit=r['source_commit'],objects=rows,complete=len(rows)==len(chosen),nro=False));print('COMPILED',u['unit'],flush=True)
