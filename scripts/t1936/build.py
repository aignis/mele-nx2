from pathlib import Path
import subprocess,json,hashlib,tempfile,sys,resource,shutil
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
H=Path(__file__).resolve().parent; S=H/'source'; O=Path('/mnt/v/masseffect/me1-sw2/out/t1936-thor-savedata'); B=Path('/tmp/me1-build/t1936'); O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True)
rows=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(name=name,command=cmd,returncode=p.returncode));assert p.returncode==0,(name,p.stderr[-2000:]);return p.stdout
cross='/home/icasula/e2-t238-toolchain/usr/bin/aarch64-linux-gnu-g++-13'
for target,cc,cpp,ar,flags in [('host','gcc','g++','ar',[]),('aarch64-linux','aarch64-linux-gnu-gcc',cross,'aarch64-linux-gnu-ar',[])]:
 D=O/target;D.mkdir(exist_ok=True);objs=[]
 for n in ['lift_savedata.c','lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
  obj=D/(Path(n).stem+'.o');run([cpp if n.endswith('cpp') else cc,'-std='+('c++23' if n.endswith('cpp') else 'gnu11'),*(['-B/usr/aarch64-linux-gnu/bin/','-isystem','/usr/lib/gcc-cross/aarch64-linux-gnu/13/include','-isystem','/usr/aarch64-linux-gnu/include'] if target!='host' else []),'-O2','-g','-pthread','-I'+str(S),'-I'+str(S/'psf_upstream'),'-c',str(S/n),'-o',str(obj)],target+'-'+obj.stem);objs.append(str(obj))
 run([ar,'rcs',str(D/'libthor_savedata.a'),*objs],target+'-archive')
 check=B/(target+'-check.o');run([cc,'-O1','-g','-pthread','-I'+str(S),'-c',str(S/'check.c'),'-o',str(check)],target+'-check-compile')
 exe=B/(target+'-check');run([cpp,*(['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/lib/','-B/usr/aarch64-linux-gnu/bin/','-L/home/icasula/e2-t238-toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13'] if target!='host' else []),'-pthread',*(['-static'] if target!='host' else []),str(check),str(D/'libthor_savedata.a'),'-Wl,--wrap=write,--wrap=fsync','-o',str(exe)],target+'-test-link')
 import fixtures
 prefix=['qemu-aarch64-static'] if target!='host' else []
 for scenario in ['cycle','fixture','errors']:
  with tempfile.TemporaryDirectory(prefix='t1936-'+target+'-',dir=B) as tmp:
   app=Path(tmp)/'app0/sce_sys';app.mkdir(parents=True)
   if scenario=='errors':(app/'save_data.png').mkdir()
   else:(app/'save_data.png').write_bytes(fixtures.PIXEL)
   if scenario=='fixture':fixtures.seed(tmp)
   for mode in (['write','read'] if scenario=='cycle' else [scenario]):run([*prefix,str(exe),mode,tmp],target+'-'+mode)
   if scenario!='errors':fixtures.check(tmp,scenario=='fixture')
 inputs={str(p.relative_to(H)):sha(p) for p in S.rglob('*') if p.is_file()}
receipt=dict(task='T1936',status='PASS_ISOLATED_LINUX_PROVIDER',inputs=inputs,commands=rows,artifacts={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.suffix in ['.o','.a']},platform_delta='none: existing non-__SWITCH__ POSIX branch, real pthread mutex and PSF retained',limits=['No Thor device execution or game startup','No Bionic ABI certification: target is static AArch64 GNU/Linux as T1931','Inherited Switch object to source provenance not rebuilt','No real saves accessed'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS',len(rows),'commands')
