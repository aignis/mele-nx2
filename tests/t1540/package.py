from pathlib import Path
import subprocess,json,hashlib,shutil
O=Path(__file__).resolve().parent.parent;T=O/'tests';R=Path('/mnt/c/src/PS4Recomp-t1540');W=Path('/home/icasula/e1-t1540-flags-extended');G='/mnt/c/Program Files/Git/cmd/git.exe'
def git(*args):return subprocess.check_output([G,'-C','C:/src/PS4Recomp-t1540',*args],text=True).strip()
assert git('status','--porcelain')==''
for base,name in [('678cff3b','recompiler.patch'),('5816b96','recompiler-full.patch')]:
 (O/name).write_bytes(subprocess.check_output([G,'-C','C:/src/PS4Recomp-t1540','diff','--binary',base,'HEAD']))
for name in git('diff','--name-only','5816b96','HEAD').splitlines():
 p=O/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,p)
cases=json.loads((T/'scenario-definitions.json').read_text());results=[]
for c in cases:
 p=T/('case-'+c['name'])/'comparison.json';r=json.loads(p.read_text());assert r['status']=='PASS' and r['cases']==4096 and all(r[k]==v for k,v in c.items()),p
 r.setdefault('original_scope_label',r['scope']);r['scope']='Actual x86 versus opt-in safe-lifter and real typed bridge: 16 GPR, 32 vector halves, 64 stack bytes; defined integer flags selected by per-case input mask. PF/AF generation or preservation is opcode-dependent; undefined flags are excluded.';p.write_text(json.dumps(r,indent=2))
 results.append(dict(name=c['name'],cases=4096,mask=c['mask'],comparison_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),native_sha256=r['native_sha256'],arm_sha256=r['arm_sha256']))
assert len(results)==523,len(results)
(T/'results.json').write_text(json.dumps(dict(status='PASS',scenarios=len(results),cases=len(results)*4096,results=results),indent=2))
for name in ['isa-summary.json','codegen-equivalence.json']:
 r=json.loads((T/name).read_text());assert r['status']=='PASS'
isa=json.loads((T/'isa-summary.json').read_text());assert len(isa['objects'])==len(results)
before=json.loads((T/'conservative-before.json').read_text());after=json.loads((T/'conservative-after.json').read_text());assert before['status']=='FAIL' and len(before['failures'])==3584 and after['status']=='PASS'
assert before['native_sha256']==after['native_sha256']==after['arm_sha256']
assert before['native_sha256']!=before['arm_sha256']
for name,key in [('conservative-before-native.bin','native_sha256'),('conservative-before-arm.bin','arm_sha256')]:assert hashlib.sha256((T/name).read_bytes()).hexdigest()==before[key]
project=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
manifest=[]
for p in sorted(O.rglob('*')):
 if not p.is_file() or p.name in ['receipt.json','manifest.json','core'] or p.suffix in ['.exe','.o'] or p.name in ['arm','native'] or '__pycache__' in p.parts:continue
 manifest.append(dict(path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(O/'manifest.json').write_text(json.dumps(manifest,indent=2))
(O/'receipt.json').write_text(json.dumps(dict(task='T1540 (extended PF AF)',project_commit=project,recompiler_commit=git('rev-parse','HEAD'),recompiler_base='678cff3b',safe_core='98678c15',branch='e1/t1540-flags-extended',ready_for_scoped_cpu_review=True,dominant_requested_opcodes_exercised=True,whole_corpus_cpu_blocker_resolved=False,ready_for_game_activation=False,ready_for_NRO=False,default_off=True,reference_126_129_untouched=True,scenarios=len(results),native_qemu_cases=len(results)*4096,additional_conservative_regression_cases=4096,conservative_before_failures=3584,conservative_after_failures=0,switch_isa_words=isa['words'],manifest_files=len(manifest),remaining='Exact closed opcode/form scope in RECIPE.txt and remaining-families.json; next large neutral VMOVUPS / VMOVSS; missing LOCK arithmetic and BMI coverage. No game producer contracts supplied.'),indent=2))
print('Packaged',len(manifest),'files;',len(results),'scenarios;',len(results)*4096,'differentials; scoped CPU only')
