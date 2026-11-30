from pathlib import Path
import subprocess,shutil,tempfile,json,hashlib,difflib
H=Path(__file__).resolve().parent
O=Path('/mnt/v/masseffect/me1-sw2/out/126-savedata-stat');S=O/'source';S.mkdir(exist_ok=True)
B=O.parent/'126-savedata-fix';R=O/'recipe';R.mkdir(exist_ok=True)
for n in ['lift_savedata.c','lift_savedata.h','lift_savedata_psf.cpp','lift_savedata_psf.h']:shutil.copy2(H/n,S/n)
shutil.copytree(H/'psf_upstream',S/'psf_upstream',dirs_exist_ok=True)
shutil.copytree(H/'upstream',O/'reference',dirs_exist_ok=True)
for n in ['native.c','native.py','statcheck.c','package.py','RECIPE.txt','finalize.py']:shutil.copy2(H/n,R/n)
logs=[]
def run(c):
 r=subprocess.run(c,capture_output=True,text=True);logs.append(str(c)+'\n'+r.stdout+r.stderr);(O/'tests.log').write_text('\n'.join(logs));assert r.returncode==0,r.stderr
f=['-O1','-g','-pthread','-fsanitize=address,undefined','-fno-pie']
with tempfile.TemporaryDirectory(prefix='t1512-') as tmp:
 T=Path(tmp)
 for n in ['lift_savedata_psf.cpp','psf_upstream/psf.cpp']:run(['g++','-std=c++23',*f,'-I'+str(S/'psf_upstream'),'-c',str(S/n),'-o',str(T/(Path(n).stem+'.o'))])
 for backend in ['posix','switch']:
  defs=['-D__SWITCH__'] if backend=='switch' else []
  run(['gcc','-std=gnu11',*f,*defs,'-c',str(S/'lift_savedata.c'),'-o',str(T/'provider.o')])
  run(['gcc','-std=gnu11',*f,*defs,'-I'+str(S),'-c',str(H/'statcheck.c'),'-o',str(T/'check.o')])
  run(['g++',*f,'-no-pie',str(T/'check.o'),str(T/'provider.o'),str(T/'lift_savedata_psf.o'),str(T/'psf.o'),'-ldl','-o',str(T/'check')])
  root=T/backend;shutil.copytree(O.parent/'126-real-profile-load/input-copy',root)
  (root/'268435457/M1.GamerProfile/link').symlink_to('/etc/passwd')
  run([str(T/'check'),'unused',str(root)])
(O/'objects').mkdir(exist_ok=True);commands=[]
for cmd in json.loads((B/'commands.json').read_text()):
 c=[v.replace(str(B),str(O)) for v in cmd];run(c);commands.append(c)
(O/'commands.json').write_text(json.dumps(commands,indent=2))
(O/'delta.patch').write_text(''.join(difflib.unified_diff((B/'source/lift_savedata.c').read_text().splitlines(True),(S/'lift_savedata.c').read_text().splitlines(True),fromfile='a/lift_savedata.c',tofile='b/lift_savedata.c')))
print('PASS: POSIX and Switch-path stat ASan/UBSan; three Switch PIE objects')
