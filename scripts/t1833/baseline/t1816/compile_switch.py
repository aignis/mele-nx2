"""Compile only the isolated memcmp selector; preserve unready bank status."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil
H=Path(__file__).resolve().parent;repo=H.parents[1];O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp');B=Path('/tmp/me1-build/t1816');B.mkdir(parents=True,exist_ok=True)
meta=(repo/'.git').read_text().strip()[8:].replace('V:/','/mnt/v/').replace('C:/','/mnt/c/');os.environ['GIT_DIR']=meta;os.environ['GIT_WORK_TREE']=str(repo)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert read(O/'precompile-remote.json')['remote_sha']==commit
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
wrapper=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py');assert sha(wrapper)=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
bindings=read(H/'header-binding.json')
for row in bindings: assert sha(row['original_path'])==row['sha256']
flags=read(O/'off-reproduction.json')['command'];flags=flags[:flags.index('-c')];flags.insert(1,'-I'+str(H/'include'))
obj=B/'lift_dispatch.o';dep=B/'selector.d'
cmd=['python3',str(wrapper),'--object',str(obj),'--output-receipt',str(O/'lift_dispatch.o.receipt.json'),'--source-repo',str(repo),'--source-commit',commit,'--source','scripts/t1816/candidate-lift_dispatch.c='+str(H/'candidate-lift_dispatch.c'),'--depfile',str(dep),'--depfile-repo-root',str(repo)]
for row in bindings:
 if 'git_path' in row:cmd+=['--header',row['git_path']+'='+str(H/'include'/Path(row['git_path']).name)]
cmd+=['--',*flags,'-MF',str(dep),'-c',str(H/'candidate-lift_dispatch.c'),'-o',str(obj)]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile-switch.log').write_text(p.stdout+p.stderr);print('COMPILE',p.returncode,p.stderr[-1800:]);assert p.returncode==0
for row in bindings:assert sha(row['original_path'])==row['sha256']
shutil.copy2(obj,O/obj.name);shutil.copy2(dep,O/'selector.d')
(O/'external-headers.json').write_text(json.dumps(dict(toolchain_headers=[x for x in bindings if 'git_path' not in x],before_after_identical=True),indent=2)+'\n')
p=subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/isa-candidate-runner/templates/audit.py',str(O/obj.name),str(O/'lift_dispatch.o.isa.json')],capture_output=True,text=True);(O/'isa-switch.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
isa=read(O/'lift_dispatch.o.isa.json');assert not isa['prohibited'] and not isa['observed_sme_sve']
print('SWITCH_OBJECT_PREPARED_NOT_READY',sha(obj),'COMMIT',commit)
