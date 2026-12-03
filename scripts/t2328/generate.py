"""Frozen AF candidate; exact source snapshot, original CFG and F3 control intact."""
from pathlib import Path
import subprocess,hashlib,json,tarfile,io,tempfile,datetime,shutil
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2328-af-variant';G=Path('C:/src/PS4Recomp-e1-native-compose');O.mkdir(exist_ok=True,parents=True)
GC='59d35b1ab73177231cc789ef0fd2f7902054fdcc';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def git(*args):return subprocess.check_output(['git','-C',str(G),*args])
assert min(shutil.disk_usage(p).free for p in ['C:/','V:/'])>40*1024**3
assert git('rev-parse',GC).decode().strip()==GC
remote=git('ls-remote','https://github.com/aignis/PS4Recomp.git','refs/heads/entrega/2326-af-liveness').decode();assert remote.split()[0]==GC
control=R/'out/t2273-jump-metadata';f3=control/'lift-host-thor-f3-t2273';assert sha(f3)=='7d26caaae3b0a36f91a644b5f702deae7396467ca70a1c5e69a31c1a9079743c'
src=Path(tempfile.gettempdir())/('me1-t2328-'+GC[:8]);src.mkdir(exist_ok=False);sources=[]
with tarfile.open(fileobj=io.BytesIO(git('archive','--format=tar',GC))) as tf:
 for m in tf.getmembers():
  if not m.isfile():continue
  p=src/m.name;assert p.resolve().is_relative_to(src.resolve());p.parent.mkdir(parents=True,exist_ok=True);data=tf.extractfile(m).read();p.write_bytes(data)
  if p.suffix in ['.go','.s','.c','.h'] or p.name in ['go.mod','go.sum']:sources.append(dict(path=m.name,sha256=sha(p),blob_sha256=hashlib.sha256(data).hexdigest()))
save('generator-sources.json',dict(repository=str(G),source_snapshot=str(src),commit=GC,files=sources,remote=remote))
cmds=[['go','test','./pkg/disasm','./pkg/lifter'],['go','test','./cmd/t2213','-run','TestTemplates|TestProfilerResidual|TestSavedTables'],['go','build','-o',str(O/'relift.exe'),'./cmd/t2213'],['go','build','-o',str(O/'bank.exe'),'./cmd/t2326bank'],[str(O/'bank.exe'),str(O/'cases.json')]]
with (O/'quick-tests-build.log').open('w') as log:
 for cmd in cmds:
  print('RUN',cmd,flush=True);subprocess.run(cmd,cwd=src,stdout=log,stderr=subprocess.STDOUT,check=True)
assert all(sha(src/r['path'])==r['blob_sha256'] for r in sources)
m=json.loads((R/'out/t2213-f3-corpus/input-manifest.json').read_text());assert len(m['inputs'])==466
for x in m['inputs']:assert sha(x['path'].replace('/mnt/v/','V:/'))==x['sha256']
image=Path(m['image']['path'].replace('/mnt/v/','V:/'));assert sha(image)==m['image']['sha256']
shutil.copyfile(control/'inventory.json',O/'inventory.json');shutil.copyfile(control/'inventory-resolution.json',O/'inventory-resolution.json')
cmd=[str(O/'relift.exe'),str(image),str(R/'out/t2213-f3-corpus/inputs'),str(O/'emitted')]
g=dict(task='T2328',generator_commit=GC,generator_executable_sha256=sha(O/'relift.exe'),command=cmd,profiler=False,PF_liveness=True,AF_liveness=True,CF_OF_conservative=True,source_manifest_sha256=sha(O/'generator-sources.json'),quick_test_commands=cmds,control_ELF_sha256=sha(f3),utc_start=datetime.datetime.now(datetime.timezone.utc).isoformat())
save('generation.json',g)
with (O/'relift.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
g.update(returncode=p.returncode,utc_end=datetime.datetime.now(datetime.timezone.utc).isoformat());save('generation.json',g);assert p.returncode==0
assert len(list((O/'emitted').glob('code_*/*.s')))==465
print('GENERATED465+synthetic',flush=True)
