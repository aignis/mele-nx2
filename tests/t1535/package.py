from pathlib import Path
import subprocess,json,hashlib,shutil
O=Path(__file__).resolve().parent.parent;T=O/'tests';R=Path('/mnt/c/src/PS4Recomp-t1535');W=Path('/home/icasula/e1-t1535-safe-flags')
G='/mnt/c/Program Files/Git/cmd/git.exe'
def git(*args):return subprocess.check_output([G,'-C','C:/src/PS4Recomp-t1535',*args],text=True).strip()
assert git('status','--porcelain')==''
changed=git('diff','--name-only','5816b96','HEAD').splitlines()
for name in changed:
 p=O/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,p)
(O/'recompiler.patch').write_bytes(subprocess.check_output([G,'-C','C:/src/PS4Recomp-t1535','diff','--binary','5816b96','HEAD']))
results=[]
for p in sorted(T.glob('case-*/comparison.json')):
 r=json.loads(p.read_text());assert r['status']=='PASS' and r['cases']==256,p
 results.append(dict(name=p.parent.name,cases=r['cases'],comparison_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),native_sha256=r['native_sha256'],arm_sha256=r['arm_sha256'],mask='0xcc5' if p.parent.name.startswith(('case-and','case-or','case-xor','case-test')) else '0xcd5'))
assert len(results)==60,len(results)
(T/'results.json').write_text(json.dumps(dict(status='PASS',scenarios=len(results),cases=sum(r['cases'] for r in results),results=results),indent=2))
isa=json.loads((T/'isa-summary.json').read_text());assert isa['status']=='PASS' and len(isa['objects'])==60
manifest=[]
for p in sorted(O.rglob('*')):
 if not p.is_file() or p.name in ['receipt.json','manifest.json'] or p.suffix in ['.exe','.o'] or p.name in ['arm','native'] or 'core'==p.name or '__pycache__' in p.parts:continue
 manifest.append(dict(path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(O/'manifest.json').write_text(json.dumps(manifest,indent=2))
project=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
(O/'receipt.json').write_text(json.dumps(dict(task='T1535 (PF AF modeling)',project_commit=project,recompiler_commit=git('rev-parse','HEAD'),recompiler_base='5816b96',safe_core='98678c15',branch='e1/t1535-safe-flags',ready_for_scoped_cpu_review=True,whole_corpus_cpu_blocker_resolved=False,ready_for_game_activation=False,ready_for_NRO=False,default_off=True,reference_126_129_untouched=True,scenarios=len(results),native_qemu_cases=sum(r['cases'] for r in results),switch_isa_words=isa['words'],manifest_files=len(manifest),remaining='Closed admission rejects shifts, atomic/string/bit producers, x87 consumers and all unlisted operations. No game producer contracts supplied.'),indent=2))
print('Packaged',len(manifest),'files;',len(results),'scenarios;',sum(r['cases'] for r in results),'differentials; scoped CPU only')
