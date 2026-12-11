"""Compile an exact Git source snapshot, then run the directed differential bank."""
from pathlib import Path
import subprocess,tarfile,io,hashlib,json,tempfile,datetime
W=Path(__file__).resolve().parents[2];G=Path('C:/src/PS4Recomp-e1-native-compose')
O=Path('V:/masseffect/me1-sw2/out/t2326-af');O.mkdir(exist_ok=True,parents=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args])
gc=git(G,'rev-parse','HEAD').decode().strip();pc=git(W,'rev-parse','HEAD').decode().strip()
assert git(G,'merge-base',gc,'42b08eee').decode().strip()==git(G,'rev-parse','42b08eee').decode().strip()
S=Path(tempfile.gettempdir())/('me1-t2326-'+gc[:8]);S.mkdir(exist_ok=True)
archive=git(G,'archive','--format=tar',gc);sources=[]
with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
 for m in tf.getmembers():
  if not m.isfile():continue
  dest=S/m.name;assert dest.resolve().is_relative_to(S.resolve())
  dest.parent.mkdir(exist_ok=True,parents=True);data=tf.extractfile(m).read();dest.write_bytes(data)
  if dest.suffix in ['.go','.s','.h','.c'] or dest.name in ['go.mod','go.sum']:
   sources.append(dict(path=m.name,blob_sha256=sha(data),compiled_source_sha256=sha(dest.read_bytes())))
cmds=[['go','test','./pkg/disasm','./pkg/lifter'],['go','test','./cmd/t2213','-run','TestTemplates|TestProfilerResidual|TestSavedTables'],['go','vet','./pkg/disasm','./pkg/lifter','./cmd/t2213','./cmd/t2326bank'],['go','build','-o',str(O/'generator-bank.exe'),'./cmd/t2326bank'],[str(O/'generator-bank.exe'),str(O/'cases.json')]]
with (O/'go.log').open('w') as log:
 for cmd in cmds:
  print('RUN',cmd,flush=True);subprocess.run(cmd,cwd=S,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
assert all(sha((S/r['path']).read_bytes())==r['blob_sha256'] for r in sources)
bank=git(W,'show',pc+':scripts/t2326/bank.py');(O/'bank.py').write_bytes(bank)
with (O/'bank.log').open('w') as log:subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/t2326-af/bank.py'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
result=json.loads((O/'result.json').read_text());rows=json.loads((O/'cases.json').read_text());stats={}
for mode in ['off','on']:
 stats[mode]=dict(context_calls=sum(r[mode].count('bl _recomp_guest_context_v2') for r in rows),af_stores=sum(r[mode].count('#0x9d]') for r in rows),pf_stores=sum(r[mode].count('#0x9c]') for r in rows))
assert stats['on']['context_calls']<stats['off']['context_calls']
receipt=dict(task='T2326',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),generator_commit=gc,project_commit=pc,generator_base='42b08eee',source_snapshot=str(S),source_blob_checks=sources,commands=cmds,bank_source_blob_sha256=sha(bank),binary_sha256=sha((O/'generator-bank.exe').read_bytes()),cases_sha256=sha((O/'cases.json').read_bytes()),result=result,emission_totals=stats,limits=['Directed bank only; no corpus regeneration, NRO, Thor or physical performance acceptance','Only GPRs are compared; scalar emitted paths do not exercise SIMD','Synthetic x16-only helper ABI model; runtime TLS helper not tested here'])
(O/'provenance.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(result['status'],stats,flush=True)
