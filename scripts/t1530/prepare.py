"""T1513 (medida Normandy): validate/stage only, never link."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
R=Path('/home/icasula/e2-t1530-compose128-fixed')
O=Path('/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-fixed')
B=O.parent/'126-jumptable-savedata-prepared'; P=O.parent/'128-normandy-profile-runtime'
E=O.parent/'128-texture-identity-gating-fixed'; T='128-normandy-profile-fixed-ME1'
OLD=Path('/home/icasula/e2-t1497-compose126/runtime/switch/build-126-jumptable-savedata-ME1')
NRO='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def manifest(p):
 rows={}
 for line in (p/'SHA256SUMS').read_text().splitlines():
  h,n=line.split(None,1);n=n.lstrip('*');assert sha(p/n)==h,n;rows[n]=h
 return rows
def stage(src,dst,h):
 assert sha(src)==h,str(src);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
 assert sha(dst)==h,str(dst)
a=argparse.ArgumentParser();a.add_argument('--texture-binding',type=Path);args=a.parse_args()
subprocess.run(['git','-C',str(R),'merge-base','--is-ancestor','c85e557982eb054a9f2d5fc1c0d09c4a87817ada','HEAD'],check=True)
i=read(B/'identity-effective.json');p=read(P/'receipt.json')
assert i['NRO']['sha256']==NRO and p['reference_nro']==i['NRO']
assert p['ready'] is True and p['commit']=='06a3fc77c8aec6744d90c524189c5970e53bfa0d'
checks={'base_files':len(manifest(B)),'runtime_files':len(manifest(P))}
assert p['tests']['status']=='PASS' and p['corpus_changed'] is False and p['dispatch_policy_changed'] is False
assert set(p['replacements'])=={'lift_threads.o','lift_dispatch.o','lift_overlay.o','lift_perf.o'}
build=R/'runtime/switch'/('build-'+T);build.mkdir(exist_ok=True)
assert not (build/(T+'-nx2.elf')).exists() and not (R/'runtime/switch'/(T+'.nro')).exists(),'preparation requires no final output'
runtime=dict(i['runtime']);archives=dict(i['effective_archives'])
for n,h in runtime.items():stage(OLD/n,build/n,h)
for n,h in p['replacements'].items():
 stage(P/'objects'/n,build/n,h);runtime[n]=h
for path,h in i['corpus'].items():assert sha(path)==h,path
for path,h in archives.items():assert sha(path)==h,path
for path,v in i['configs'].items():assert sha(path)==v['sha256'],path
prof=next(path for path in archives if path.endswith('off/libguest_profiler_switch.a'))
for n,h in p['OFF'].items():
 assert h==(i['runtime'][n] if n in i['runtime'] else archives[prof])
 stage(P/'off'/n,O/'off'/n,h)
newprof=O/'libguest_profiler_switch.a';stage(P/p['profiler_archive']['path'],newprof,p['profiler_archive']['sha256'])
del archives[prof];archives[str(newprof)]=p['profiler_archive']['sha256']
stage(P/'dictionary126.json',O/'dictionary126.json',p['dictionary']['sha256'])
for n in ('test-preset.json','corpus.rsp'):shutil.copy2(B/n,O/n)
base_tests=P/'reference-tests-t1428'
assert base_tests.is_dir(),'tests/t1428 required'
tests={str(x.relative_to(base_tests)):sha(x) for x in base_tests.rglob('*') if x.is_file() and '__pycache__' not in x.parts}
assert tests,'empty t1428'
for n,h in tests.items():assert sha(R/'tests/t1428'/n)==h,n
shutil.copytree(base_tests,O/'reference-tests-t1428',dirs_exist_ok=True)
base_link=read(B/'link-command.json');link=dict(base_link)
cmd=[x.replace('126-jumptable-savedata-ME1',T) for x in base_link['command']]
cmd=[('T1214_PROFILER_LIB='+str(newprof)) if x.startswith('T1214_PROFILER_LIB=') else ('SWITCH_CORPUS_RSP='+str(O/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
link['cwd']=str(R/'runtime/switch')
texture_status='PENDING';binding_hash=None
if args.texture_binding:
 assert args.texture_binding.resolve().parent==E.resolve() and (E/'RECIPE.txt').is_file()
 assert sha(args.texture_binding)=='6f9997f9626c37a4b11dd2bd15f9414d7a0405cabfc99eb9f85fbceaac99f236'
 manifest(E);e=read(args.texture_binding)
 assert e['ready'] is True and e['verification']=='PASS' and e['reference_nro_sha256']==NRO and e['runtime_commit']==p['commit']
 assert e['replacements'],'empty texture replacements'
 seen=set()
 for rep in e['replacements']:
  kind=rep['kind'];ref=rep['reference'];assert (kind,ref) not in seen;seen.add((kind,ref))
  src=(E/rep['path']).resolve();assert src.is_relative_to(E.resolve())
  assert sha(src)==rep['sha256']
  if kind=='runtime':
   assert ref in i['runtime'] and ref not in p['replacements'] and ref==Path(ref).name
   assert rep['reference_sha256']==i['runtime'][ref]
   stage(src,build/ref,rep['sha256']);runtime[ref]=rep['sha256']
  else:
   assert kind=='archive' and ref in i['effective_archives'] and ref!=prof
   assert rep['reference_sha256']==i['effective_archives'][ref]
   assert any(ref in x for x in cmd),'archive needs explicit command mapping'
   cmd=[x.replace(ref,str(src)) for x in cmd];del archives[ref];archives[str(src)]=rep['sha256']
 texture_status='BOUND; FINAL LINK RESERVED';binding_hash=sha(args.texture_binding)
 link.update(command=cmd,status=texture_status,execution_authorized=False)
else:link.pop('command');link.update(status='BLOCKED: TEXTURE PACKAGE REQUIRED',execution_authorized=False)
dump('link-command.json',link)
off=dict(base_link);off['status']='REFERENCE126 ONLY; NOT EXECUTED';dump('off-link-command.json',off)
assert len(runtime)==66 and len(i['corpus'])==466
assert {n:sha(build/n) for n in runtime}==runtime
receipt=dict(task='T1513 (medida Normandy)',status='PREPARATION COMPLETE; NO FINAL NRO',base_nro=i['NRO'],base_commit=i['composition_commit'],runtime_commit=p['commit'],composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),worktree=str(R),checks=checks,runtime=runtime,corpus=i['corpus'],effective_archives=archives,configs=i['configs'],tests_t1428=tests,OFF=p['OFF'],texture_recipe=str(E/'RECIPE.txt'),texture_status=texture_status,texture_binding_sha256=binding_hash,dictionary='reference only; regenerate from final ELF/NRO',NRO_built=False,review_started=False,FTP=False)
dump('preparation.json',receipt)
# Only deliver preparation files, not a purported final executable.
files=[x for x in O.rglob('*') if x.is_file() and x.name!='SHA256SUMS' and '__pycache__' not in x.parts]
(O/'SHA256SUMS').write_text(''.join(sha(x)+'  '+str(x.relative_to(O))+'\n' for x in sorted(files)))
print('PASS preparation: 66 runtime, 466 corpus,',len(tests),'t1428 files;',texture_status)
