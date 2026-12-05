"""WSL: python3 scripts/t3482/build.py /mnt/v/.../switch2pc COMMIT"""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,os,shutil,sys
W=Path(sys.argv[1]); C=sys.argv[2]; B=Path('/tmp/me1-build/t3482'); S=B/('source-'+C); O=Path('/mnt/v/masseffect/me1-sw2/out/t3482');S.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
archive=subprocess.check_output(['git','-C',str(W),'archive',C])
with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(S,filter='data')
checks={}
for p in S.rglob('*'):
 if p.is_file():
  rel=str(p.relative_to(S));blob=subprocess.check_output(['git','-C',str(W),'show',C+':'+rel],stderr=subprocess.DEVNULL);actual=os.readlink(p).encode() if p.is_symlink() else p.read_bytes();
  if rel=='tools/viewer.ps1':
   assert actual.replace(b'\r\n',b'\n')==blob;print('noncompiled tools/viewer.ps1: archive CRLF conversion verified',flush=True);continue
  assert blob==actual,rel;checks[rel]=sha(blob)
records=[]
def run(name,cmd,env=None):
 p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180);(O/(name+'.log')).write_text(p.stdout+p.stderr);records.append(dict(name=name,command=cmd,returncode=p.returncode,log_sha256=sha((O/(name+'.log')).read_bytes())));assert p.returncode==0,(name,p.stderr[-1500:]);print(name,'PASS',flush=True)
run('configure',['cmake','-S',str(S),'-B',str(B/'build'),'-DCMAKE_TOOLCHAIN_FILE='+str(S/'cmake/aarch64-linux-gnu.cmake'),'-DS2PC_BUILD_TESTS=ON','-DCMAKE_DISABLE_FIND_PACKAGE_X11=TRUE'])
run('build',['cmake','--build',str(B/'build'),'--target','hos_cpu','test_svc','test_affinity','-j4'])
lib=B/'build/shims/hos_cpu/libhos_cpu.so';shutil.copyfile(lib,O/'libhos_cpu.so')
exe=B/'test_budget'
run('compile-budget',['aarch64-linux-gnu-gcc','-O2','-Wall','-Wextra','-Werror','-I'+str(S/'shims/hos_cpu'),'-I'+str(S/'src'),str(S/'tests/test_memory_budget.c'),'-L'+str(O),'-Wl,-rpath,'+str(O),'-lhos_cpu','-o',str(exe)])
q=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'];base=dict(os.environ,HOS_CPU_CORES='6',LD_LIBRARY_PATH=str(O))
run('affinity-six',q+[str(B/'build/tests/test_affinity')],base)
for name,value,arg in [('budget-sufficient','0x140000000',[]),('budget-insufficient','0xcd400000',['--insufficient']),('budget-default',None,['--insufficient']),('budget-invalid','nonsense',['--init-reject']),('image-insufficient','0x200000',['--init-reject'])]:
 env=base.copy();env.pop('HOS_BANK_MEMORY_SIZE',None)
 if value is not None:env['HOS_BANK_MEMORY_SIZE']=value
 run(name,q+[str(exe)]+arg,env)
for name,value in [('svc-default',None),('svc-bank','0x140000000')]:
 env=dict(base,HOS_CPU_CORES='4');env.pop('HOS_BANK_MEMORY_SIZE',None)
 if value:env['HOS_BANK_MEMORY_SIZE']=value
 run(name,q+[str(B/'build/tests/test_svc')],env)
original=Path('/mnt/v/masseffect/me1-sw2/out/t3468/libhos_cpu.so');assert sha(original.read_bytes())=='6041e4bc059b0fa035ebf15e0ad1a3f7821b4fa23979082dd6f7d1a08c095b83'
(O/'build-receipt.json').write_text(json.dumps(dict(commit=C,source_archive_sha256=sha(archive),source_blob_sha256=checks,commands=records,library_sha256=sha(lib.read_bytes()),original_library_unchanged=True,limits=['Virtual address reservation and sampled writable pages, not guaranteed physical RAM commitment or Horizon equivalence.','Guest accounting includes heap, module images and main stack per existing model; host services and Linux overcommit remain separate.']),indent=2)+'\n')
print('LIBRARY',sha(lib.read_bytes()),flush=True)
