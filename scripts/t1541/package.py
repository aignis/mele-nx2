from pathlib import Path
import json,subprocess,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-producer-real-stop');S=O/'source';S.mkdir(exist_ok=True)
base='d27c839438b6429f174ee91b7c86a0634a5ca4bf';commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results=json.loads((O/'results.json').read_text());assert len(results)==25
proof=json.loads((O/'switch-results.json').read_text());assert all(v for k,v in proof.items() if k.endswith('equivalent'))
changed=subprocess.check_output(['git','-C',str(R),'diff','--name-only',base,commit],text=True).splitlines()
for rel in changed:
 if rel.startswith('runtime/'):
  target=S/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,target)
(O/'delta.patch').write_bytes(subprocess.check_output(['git','-C',str(R),'diff','--binary',base,commit]))
for name in ['producer-contract.json','run.py','switch_check.py','test_real.c','package.py']:shutil.copyfile(R/'scripts/t1541'/name,O/name)
D=O/'objects-test-only';D.mkdir(exist_ok=True);B=Path('/home/icasula/e2-t1541-test/switch')
for p in B.glob('*-on.o'):shutil.copyfile(p,D/p.name)
recipe=(R/'scripts/t1541/recipe.txt').read_text()
(O/'RECIPE.txt').write_text(recipe.replace('@COMMIT@',commit))
receipt=dict(task='T1541',commit=commit,base=base,ready='SOURCE_ONLY',on_ready=False,nro_payload=False,tests=len(results),changed_files=changed,source_hashes={str(p.relative_to(S)):sha(p) for p in S.rglob('*') if p.is_file()},prior_package_receipt=sha(O.parent/'130-producer-integration/receipt.json'),contract_sha256=sha(O/'producer-contract.json'))
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts)
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in files));print(json.dumps(dict(commit=commit,hashes=len(files),tests=len(results),on='BLOCKED')))
