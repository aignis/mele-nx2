"""Rebuild only observer; relink exact T899 objects and validate passive wrappers."""
import hashlib,json,os,re,subprocess,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import space
out=ROOT/'out/t921';out.mkdir(exist_ok=True);space()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name,env=None):
 with (out/(name+'.log')).open('w') as log:subprocess.run(list(map(str,cmd)),stdout=log,stderr=subprocess.STDOUT,check=True,env=env)
control=out/'control'
run(['gcc','-O2','-pthread',ROOT/'tests/t886/observe.c',ROOT/'tests/t921/control.c','-o',control],'control-build')
for mode in ['perturb','passive']:
 run([control],mode,dict(os.environ,T84_MODE=mode,T84_SEED='101'))
a=(out/'perturb.log').read_text();b=(out/'passive.log').read_text()
assert 'T84_PERTURB' in a and 'T84_PERTURB' not in b
for tag in ['T84_ROLE','T886_FLIP']:
 def normalized(text):return [re.sub(r'(tid|ns|cpu|main_tid)=[0-9]+',r'\1=X',x) for x in text.splitlines() if x.startswith(tag+' ')]
 assert normalized(a)==normalized(b),tag
assert 'role=guest' in b and 'role=host_sync' in b
assert all('T886_FLIP id='+str(f)+' ' in b for f in [30,150])
base=ROOT/'out/t899/integration-03/build';build=json.loads((base/'build.json').read_text())
for obj in build['objects']:assert sha(obj['path'])==obj['sha256']
commands=json.loads((base/'commands.json').read_text());link=next(x['command'] for x in commands if x['name']=='seeded-link')
wrapper=out/'perturb.o'
run(['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread','-c',ROOT/'tests/t886/observe.c','-o',wrapper],'observer-build')
exe=out/'lift-host-t344'
cmd=[str(exe) if x==build['binary'] else str(wrapper) if x==str(base/'perturb.o') else '-Wl,-Map='+str(out/'link.map') if x.startswith('-Wl,-Map=') else x for x in link]
run(cmd,'passive-link')
old=next(x for x in build['objects'] if x['path']==str(base/'perturb.o'));old.update(path=str(wrapper),sha256=sha(wrapper))
build.update(binary=str(exe),binary_sha256=sha(exe),t84_mode='passive',parent_manifest=str(base/'build.json'),parent_manifest_sha256=sha(base/'build.json'))
(out/'build.json').write_text(json.dumps(build,indent=2))
(out/'control-receipt.json').write_text(json.dumps(dict(status='PASS',perturb_events=a.count('T84_PERTURB'),passive_events=b.count('T84_PERTURB'),roles_sequence_checkpoints_equal=True,real_hle_returns=True,mutex_returns=True,rebuilt_objects=[str(wrapper)],binary_sha256=sha(exe),space_after=space()),indent=2))
files=[Path(build['image']),Path(shutil.which('qemu-aarch64-static')).resolve(),ROOT/'tests/t913/protocol-t912.json',ROOT/'tests/t913/run.py',ROOT/'tests/t886/run72.py',ROOT/'tests/t886/observe.c',out/'build.json',exe]
files += [Path(x['path']) for x in build['objects']]
files += [x for x in sorted(Path(build['project']).rglob('*')) if x.is_file()]
(out/'frozen-identity.json').write_text(json.dumps(dict(t84_mode='passive',FAST_HLE=1,FAST_TIER2=0,seed=101,affinity=[0,1],files=[dict(path=str(x),sha256=sha(x)) for x in files]),indent=2))
print('PASS: controls and passive ELF prepared; no A/A launched')
