"""Compile frozen Git blobs; run the memory policy bank without corpus regeneration."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,tempfile
W=Path(__file__).resolve().parents[2];G=Path('C:/src/PS4Recomp-e1-native-compose');O=Path('V:/masseffect/me1-sw2/out/t2348-memory-order');O.mkdir(exist_ok=True)
def git(*args):return subprocess.check_output(['git','-C',str(G),*args])
c=git('rev-parse','e1/t2348-memory-order').decode().strip();S=Path(tempfile.gettempdir())/('me1-t2348-'+c[:8]);S.mkdir(exist_ok=True);sources=[]
with tarfile.open(fileobj=io.BytesIO(git('archive','--format=tar',c))) as t:
 for m in t.getmembers():
  if not m.isfile():continue
  p=S/m.name;assert p.resolve().is_relative_to(S.resolve());p.parent.mkdir(exist_ok=True,parents=True)
  b=t.extractfile(m).read()
  if p.suffix=='.go' or p.name in ['go.mod','go.sum']:
   b=git('cat-file','blob',c+':'+m.name);sources.append(dict(path=m.name,git_blob_sha256=hashlib.sha256(b).hexdigest(),used_bytes_sha256=hashlib.sha256(b).hexdigest(),transformation='identity'))
  p.write_bytes(b)
commands=[['go','test','./pkg/disasm','./pkg/lifter'],['go','test','./cmd/t2213','-run','TestMemoryOrderOptions|TestTemplates|TestProfilerResidual|TestSavedTables'],['go','vet','./pkg/disasm','./pkg/lifter','./cmd/t2213','./cmd/t2348bank'],['go','build','-o',str(O/'relift.exe'),'./cmd/t2213'],['go','build','-o',str(O/'generator.exe'),'./cmd/t2348bank'],[str(O/'generator.exe'),str(O/'cases.json')]]
with (O/'go.log').open('w') as log:
 for cmd in commands:
  print('RUN',cmd,flush=True);subprocess.run(cmd,cwd=S,stdout=log,stderr=subprocess.STDOUT,check=True)
assert all(hashlib.sha256((S/r['path']).read_bytes()).hexdigest()==r['git_blob_sha256'] for r in sources)
(O/'go-provenance.json').write_text(json.dumps(dict(task='T2348',generator_commit=c,source_snapshot=str(S),sources=sources,commands=commands,go_version=subprocess.check_output(['go','version'],text=True).strip(),binary_sha256={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in ['generator.exe','relift.exe']}),indent=2)+'\n')
with (O/'bank.log').open('w') as log:
 subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2348/bank.py'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
subprocess.run(['python',str(W/'scripts/t2348/selector.py')],check=True)
(O/'provenance.json').write_text(json.dumps(dict(task='T2348',generator_commit=c,source_snapshot=str(S),sources=sources,commands=commands,scope='Raw Git blobs for all Go/module compiler inputs; no global provenance claim for toolchains or entire project.'),indent=2)+'\n')
