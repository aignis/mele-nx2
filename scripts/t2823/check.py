"""Read-only validation of published T2819 artifacts; never runs the bank."""
from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2823';O.mkdir(exist_ok=True)
C='444d9e57de635d50fd322dd54c655eaafefb3b0d'
def git(*a):return subprocess.check_output(['git',*a],cwd=W)
def published(p):return json.loads(git('show',C+':'+p))
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):
 if str(p).startswith('/home/'):return subprocess.check_output(['wsl','-d','Ubuntu','--','sha256sum',str(p)],text=True).split()[0]
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def local(p):return p if p.startswith('/home/') else Path(p.replace('/mnt/v/','V:/'))
i=published('metadata/tasks/T2819/identity.json');x=published('metadata/tasks/T2819/result.json')
for a in i['artifacts']:
 p=R/a['path'];assert sha(p)==a['sha256'] and p.stat().st_size==a['bytes'],p
changed=git('diff','--name-only','3facb67b',C).decode().splitlines()
assert all(p.startswith(('scripts/t2819/','metadata/tasks/T2819/')) for p in changed),changed
base=R/'out/t2814/control/thor.elf';offhash=sha(base)
assert offhash=='54e717849ec2961565b1b67ed13e7a2d68f77ebe0ec4a7c023c560ff5c2952f7'
legs=[]
for name in ['run-a1-0-off','run-a1-1-on','run-a1-2-off']:
 d=R/'out/t2819'/name;r=read(d/'result.json');m=read(d/'thor-manifest.json')
 assert r['failure'] is None
 assert sha(local(m['binary']['path']))==m['binary']['sha256']==r['binary']['sha256']
 if name.endswith('off'):assert m['binary']['sha256']==offhash
 legs.append(dict(name=name,binary_sha256=m['binary']['sha256']))
on=read(R/'out/t2819/on/receipt.json');prior=read(R/'out/t2814/control/receipt.json')
old=next(p for p in prior['selected'] if p.endswith('/sw_trampoline.o'))
assert len(on['changes'])==1 and on['changes'][old].endswith('/bridge.o')
for p,h in on['selected'].items():assert sha(local(p))==h,p
retained=set(prior['selected'])-{old};assert all(on['selected'][p]==prior['selected'][p] for p in retained)
assert len(retained)==512 and len(on['selected'])==514
receipt=read(R/'out/t2819/bridge-generated.receipt.json');probe=read(R/'out/t2819/probe.receipt.json')
for r in [receipt,probe]:assert r['compile_returncode']==0
assert receipt['object']['sha256']==sha(R/'out/t2819/bridge.o')
assert probe['object']['sha256']==sha(R/'out/t2819/probe.o')
for t in receipt['transformations']:
 for e in [t['script']]+t['inputs']:
  if e.get('git_path'):
   raw=git('show',e['commit']+':'+e['git_path']);assert hashlib.sha256(raw).hexdigest()==e['git_blob_sha256']==e['sha256_before']==e['sha256_after']
assert x['validation']['OFF_text_equal'] and len(x['legs'])==3
assert [len(r['windows']) for r in x['legs']]==[3,3,3]
assert any('DVFS' in s for s in x['limits']) and any('Inclusive' in s for s in x['limits'])
verdict=dict(task='T2823',status='PASS_LIMITED_DIAGNOSTIC_DELIVERY',reviewed_commit=C,identity_sha256=hashlib.sha256(git('show',C+':metadata/tasks/T2819/identity.json')).hexdigest(),artifact_count=len(i['artifacts']),artifact_hashes='all match published identity',off_original_elf_sha256=offhash,on_elf_sha256=sha(R/'out/t2819/on/thor.elf'),retained_inputs=512,changed_paths=changed,excluded_inherited_paths=['scripts/t2786','scripts/t2812','scripts/t1958/replay_objects.py'],legs=legs,windows=9,limits=x['limits'],conclusion='Counts are completed invocations on main native thread; ON times inclusive and intrusive, not uninstrumented handler cost. OFF/ON/OFF +65.40% is observed whole-run perturbation with DVFS/drift; cannot isolate pure instrumentation overhead or infer optimization gain. No Switch or whole-program provenance claim.',tests_repeated=False)
(O/'verdict.json').write_text(json.dumps(verdict,indent=2)+'\n')
print('PASS artifacts',len(i['artifacts']),'original OFF',offhash,'nine windows; inherited paths excluded')
print('diagnostic_overhead',json.dumps(x['diagnostic_overhead'])[:1100])

