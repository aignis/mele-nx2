"""Incremental Switch object only, schema2 receipt, source identity and object ISA."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil
H=Path(__file__).resolve().parent;repo=H.parents[1];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/quota-native';T=Path('/tmp/me1-build/t1800');B=R/'out/night-20261201/indirect-counter'
meta=(repo/'.git').read_text().strip()[8:].replace('V:/','/mnt/v/').replace('C:/','/mnt/c/');os.environ['GIT_DIR']=meta;os.environ['GIT_WORK_TREE']=str(repo)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert read(O/'precompile-remote.json')['remote_sha']==commit
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
wrapper=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py');assert sha(wrapper)=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
spec=dict(name='isolated-native-quota-bypass',script=dict(local_path=str(H/'produce.py'),git_path='scripts/quota_native/produce.py'),inputs=[dict(local_path=str(B/'bare_dispatch_guest.S'))],outputs=[str(O/'bare_dispatch_guest.S')],command=['python3',str(H/'produce.py')]);(O/'transform.json').write_text(json.dumps(spec,indent=2))
flags=read(B/'compile-receipt.json')['command'];flags=flags[:flags.index('-c')]
obj=T/'bare_dispatch_guest.o'
cmd=['python3',str(wrapper),'--object',str(obj),'--output-receipt',str(O/'bare_dispatch_guest.o.receipt.json'),'--source-repo',str(repo),'--source-commit',commit,'--generated-source',str(O/'bare_dispatch_guest.S'),'--transform-spec',str(O/'transform.json'),'--header','scripts/quota_native/guest_context_asm.h='+str(H/'guest_context_asm.h'),'--',*flags,'-DLIFT_INDIRECT_CACHE','-I'+str(H),'-c',str(O/'bare_dispatch_guest.S'),'-o',str(obj)]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);print('COMPILE',p.returncode,p.stderr[-1500:]);assert p.returncode==0
shutil.copy2(obj,O/obj.name)
p=subprocess.run(['python3',str(R/'out/isa-candidate-runner/templates/audit.py'),str(O/obj.name),str(O/'bare_dispatch_guest.o.isa.json')],capture_output=True,text=True);(O/'isa.log').write_text(p.stdout+p.stderr);print('ISA',p.returncode,p.stdout[-1000:]);assert p.returncode==0
isa=read(O/'bare_dispatch_guest.o.isa.json');assert not isa['prohibited'] and not isa['observed_sme_sve']
print('OBJECT_READY_PENDING_PUBLICATION',sha(obj))
