"""Compare exact compiled inputs against final T3187 plus writer-only delta."""
import hashlib,json,subprocess
from pathlib import Path
repo=Path(__file__).resolve().parents[2];out=Path('out/t3206').resolve();out.mkdir(parents=True,exist_ok=True)
git=lambda *a:subprocess.check_output(['git','-C',str(repo),*a])
sha=lambda b:hashlib.sha256(b).hexdigest()
final=git('rev-parse','1eb47b8e').decode().strip();delta=git('rev-parse','b2866f62').decode().strip()
r=json.loads(Path('out/t3205/compile.receipt.json').read_text())
path='runtime/switch/source/t3161_joint.cpp';stage=out/'expected';target=stage/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(git('show',final+':'+path))
patch=git('diff',delta+'^',delta,'--',path);(out/'writer.patch').write_bytes(patch)
subprocess.run(['git','-c','core.autocrlf=false','apply','--unsafe-paths','--directory='+str(stage),'--whitespace=nowarn','-'],cwd=repo,input=patch,check=True)
checks=[]
for rec in r['sources']+r['headers']:
    if rec.get('origin')!='git':continue
    name=rec['git_path']
    revision=delta if name=='runtime/switch/source/lift_capture_exit.h' else final
    expected=target.read_bytes() if name==path else git('show',revision+':'+name)
    compiled=rec['sha256_after'];ok=sha(expected)==compiled==rec['sha256_before']==rec['git_blob_sha256']
    checks.append(dict(path=name,expected_from='T3187 + b2866f62 writer patch' if name==path else revision,expected_sha256=sha(expected),compiled_sha256=compiled,match=ok))
print([c for c in checks if not c['match']]); assert all(c['match'] for c in checks)
obj=Path('out/t3205/t3161_joint.o');assert sha(obj.read_bytes())==r['object']['sha256']
result=dict(task='T3206',result='PASS_INPUT_PARITY',T3187=final,writer_delta=delta,checks=checks,selected_object=r['object'],recompile_required=False,compile_receipt='out/t3205/compile.receipt.json',scope='All Git source/header dependencies recorded by compile wrapper, including forced guest-memory header; unchanged toolchain/system headers remain covered by T3205 receipt. No new link or ISA validation.')
(out/'receipt.json').write_text(json.dumps(result,indent=2));print('PASS',len(checks),'inputs; object',r['object']['sha256'])
