"""Frozen Go blobs and reused real-macro x86/QEMU bank; no game corpus regeneration."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,tempfile,shutil
R=Path(__file__).resolve().parents[2];G=Path('C:/src/PS4Recomp-t2350-e3');O=Path('V:/masseffect/me1-sw2/out/t2350-call-observers');O.mkdir(exist_ok=True)
commit='5e3f6dd';commit=subprocess.check_output(['git','-C',str(G),'rev-parse',commit]).decode().strip();S=Path(tempfile.gettempdir())/('me1-t2350-'+commit[:8]);S.mkdir(exist_ok=True)
b=subprocess.check_output(['git','-C',str(G),'archive',commit]);sources=[]
with tarfile.open(fileobj=io.BytesIO(b)) as t:
 for m in t.getmembers():
  if not m.isfile():continue
  p=S/m.name;assert p.resolve().is_relative_to(S.resolve());p.parent.mkdir(parents=True,exist_ok=True);data=t.extractfile(m).read();p.write_bytes(data)
  if p.suffix=='.go' or p.name in ['go.mod','go.sum']:sources.append(dict(path=m.name,sha256=hashlib.sha256(data).hexdigest()))
commands=[['go','test','./pkg/disasm','./pkg/lifter'],['go','vet','./pkg/disasm','./cmd/t2350bank'],['go','build','-o',str(O/'generator.exe'),'./cmd/t2350bank'],[str(O/'generator.exe'),str(O/'cases.json')]]
with (O/'go.log').open('w') as log:
 for cmd in commands:subprocess.run(cmd,cwd=S,stdout=log,stderr=subprocess.STDOUT,check=True)
assert all(hashlib.sha256((S/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in sources)
(O/'provenance.json').write_text(json.dumps(dict(commit=commit,sources=sources,commands=commands,source_transform='identity: raw git archive blobs',shared_files_edited=False),indent=2)+'\n')
prior=Path('V:/masseffect/me1-sw2/out/t2347-call-flags');source=(prior/'bank.py').read_bytes();summary=json.loads((prior/'call-summary.json').read_text());assert hashlib.sha256(source).hexdigest()==summary['transformed_driver_sha256']
out=source.replace(b'out/t2347-call-flags',b'out/t2350-call-observers').replace(b'/tmp/me1-build/t2347-bank',b'/tmp/me1-build/t2350-bank').replace(b"task='T2347'",b"task='T2350'")
# Preserve frozen real macro/header bytes used by T2347 under the new canonical output.
shutil.copytree(prior/'headers',O/'headers',dirs_exist_ok=True);(O/'bank.py').write_bytes(out)
(O/'driver-reuse.json').write_text(json.dumps(dict(prior_sha256=hashlib.sha256(source).hexdigest(),transformed_sha256=hashlib.sha256(out).hexdigest(),transform='output/temp paths and task label only; frozen actual HLE macros retained'),indent=2)+'\n')
subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/t2350-call-observers/bank.py'],check=True)
rows=json.loads((O/'cases.json').read_text());stats={m:{k:sum(r[m+'_report'][k] for r in rows) for k in rows[0][m+'_report']} for m in ['off','on']};(O/'summary.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
