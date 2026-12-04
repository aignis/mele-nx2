"""Complete T3367 header consumer closure; no archive composition or NRO."""
import io,tarfile,json,subprocess,hashlib,sys,shutil,time,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3376';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3376');S=B/'source';S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];C='107e14a7d4ef601ca6347480cc0597949577a852';BASE='506238816c9fae32768354fa0b1a5591f562cff0';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
assert subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/3367-blackbox-off'],text=True).split()[0]==C
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'renderer','runtime','scripts/t1987','scripts/t2004'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
changed=set(subprocess.check_output(G+['diff','--name-only',BASE,C,'--','renderer'],text=True).splitlines())
# Recover the complete 187-member inventory, retaining per-unit flags, and apply
# accepted integrated header precedence; latest F4 receipts override their recipes.
units={u['unit']:u['command'] for u in json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text())['units'] if u['group']=='renderer'}
latest={}
for p in (R/'out/t2181-f2').glob('*.receipt.json'):
 r=json.loads(p.read_text());latest[p.name[:-len('.receipt.json')]]=r
prefix=next(iter(latest.values()));old=prefix['sources'][0];oldroot=old['local_path'][:-len(old['git_path'])].rstrip('/')
includes=list(dict.fromkeys(x.replace(oldroot,str(S)) for x in prefix['command'] if x.startswith('-I'+oldroot)))
# The modified include family is closed within the changed headers: every
# other include site in renderer is a translation unit, so there is no hidden
# propagation through an unchanged header. Assert this before excluding units.
names={Path(p).name for p in changed};direct={}
for f in (S/'renderer').rglob('*'):
 if f.suffix not in ['.h','.cpp','.hpp']:continue
 hits=set(re.findall(r'#\s*include\s*[<"]([^>"]+)',f.read_text(errors='replace')))&names
 if hits:
  gp=f.relative_to(S).as_posix();direct[gp]=sorted(hits)
  assert f.suffix=='.cpp' or gp in changed,('unaccounted transitive consumer',gp)
(O/'include-inventory.json').write_text(json.dumps(direct,indent=2))
closure=[];rows=[];inventory=[]
for member,original in units.items():
 if member in latest:
  r=latest[member];v=r['sources'][0];root=v['local_path'][:-len(v['git_path'])].rstrip('/');cmd=[x.replace(root,str(S)) for x in r['command']]
 else:
  cmd=[x.replace('/tmp/me1-build/t1958/final-src',str(S)) for x in original]
  if not any(str(S) in x for x in cmd):inventory.append(dict(member=member,affected=False,reason='external compiler unit, no project source'));continue
  cmd[1:1]=includes
 cmd=[x for x in cmd if not x.startswith('-fdump-')];src=Path(cmd[cmd.index('-c')+1])
 if not src.is_relative_to(S):inventory.append(dict(member=member,affected=False,reason='external source unit, no project source'));continue
 gp=src.relative_to(S).as_posix()
 if gp not in direct:inventory.append(dict(member=member,source=gp,affected=False,reason='no include of modified family; header include closure asserted'));continue
 dep=B/(member+'.d');obj=B/member
 for flag,val in [('-o',str(obj)),('-MF',str(dep))]:
  if flag in cmd:cmd[cmd.index(flag)+1]=val
  else:cmd.extend([flag,val])
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,(member,p.stderr[-2500:])
 deps=[Path(x).resolve() for x in dep.read_text().replace('\\\n',' ').split(':',1)[1].split() if Path(x).is_file()]
 headers=[(q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)) for q in deps if q.is_relative_to(S) and q!=src]
 hits=sorted(changed.intersection([gp]+[x[0] for x in headers]));inventory.append(dict(member=member,source=gp,affected=bool(hits),changed_headers=hits))
 if not hits:continue
 closure.append(member);print('CONSUMER',member,flush=True)
 for enabled in [0,1]:
  # The existing buffer-cache pair is already compiled from the identical commit.
  if member=='src__video_core__buffer_cache__buffer_cache.cpp.o':
   row=next(x for x in json.loads((R/'out/t3367/objects.json').read_text())['objects'] if x['enabled']==enabled);assert sha(row['path'])==row['sha256'];rows.append(dict(row,reused=True));continue
  name=str(enabled)+'-'+member;target=O/name;rp=O/(name+'.receipt.json')
  if target.exists() and rp.exists():
   prior=json.loads(rp.read_text());assert sha(target)==prior['object']['sha256'];rows.append(dict(member=member,enabled=enabled,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=C,reused=False));print('KEEP',name,flush=True);continue
  cc=cmd.copy();cc.insert(1,'-DT3367_BLACKBOX_GUARD='+str(enabled));cc[cc.index('-o')+1]=str(obj)
  before={str(q):sha(q) for q in deps}
  receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=member,receipt_path=str(rp),command=cc,source_repo=str(R),source_commit=C,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S))
  (O/(name+'.log')).write_text(stdout+stderr);assert rc==0,(member,stderr[-2500:]);assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
  shutil.copyfile(obj,target);rows.append(dict(member=member,enabled=enabled,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=C,reused=False));print('PASS',name,flush=True)
 (O/'progress.json').write_text(json.dumps(dict(objects=rows,inventory=inventory),indent=2))
assert len(inventory)==187
(O/'objects.json').write_text(json.dumps(dict(task='T3376',source_commit=C,base=BASE,switch='T3367_BLACKBOX_GUARD',default=0,consumer_closure=closure,inventory=inventory,objects=rows,status='COHERENT_OBJECT_SETS_R0_PENDING',limits=['Replace every listed consumer as one matching OFF or ON set; do not mix variants','No archive, NRO, R0, physical equivalence or gain claimed','External generated/toolchain inputs retained by dependency hashes; no global provenance PASS']),indent=2)+'\n')
print('DONE',len(closure),'consumers',len(rows),'objects',flush=True)
