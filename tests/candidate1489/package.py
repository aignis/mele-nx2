from pathlib import Path
import subprocess,shutil,tempfile,json,hashlib,difflib,sys
HERE=Path(__file__).resolve().parent
O=Path('/mnt/v/masseffect/me1-sw2/out/126-savedata-fix');O.mkdir(exist_ok=True)
S=O/'source';S.mkdir(exist_ok=True)
if HERE!=S:
 for n in ['lift_savedata.c','lift_savedata.h','lift_savedata_psf.cpp','lift_savedata_psf.h','check.c','regression.c','fixtures.py','package.py','RECIPE.txt','finalize.py'] : shutil.copy2(HERE/n,S/n)
 shutil.copytree(HERE/'psf_upstream',S/'psf_upstream',dirs_exist_ok=True)
B=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');E=Path('/mnt/v/masseffect/me1-sw2/out/125-indirect-savedata-prepared')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(B/'source/lift_savedata.c')=='0306fdd0cacb1e1fd1138d081b9603d6a9386070e8dc5fb2b46cc104e2aac667'
logs=[]
def run(c):
 r=subprocess.run(c,capture_output=True,text=True);logs.append('COMMAND '+str(c)+'\n'+r.stdout+r.stderr)
 if r.returncode: (O/'tests.log').write_text('\n'.join(logs));raise RuntimeError('command failed '+str(c)+r.stderr)
 return r
flags=['-O1','-g','-pthread','-fsanitize=address,undefined','-fno-pie']
with tempfile.TemporaryDirectory(prefix='t1489-build-') as tmp:
 T=Path(tmp)
 for n in ['lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
  run(['g++','-std=c++23',*flags,'-I'+str(S/'psf_upstream'),'-c',str(S/n),'-o',str(T/(Path(n).stem+'.o'))])
 sys.path.insert(0,str(S));from fixtures import PIXEL,seed,check
 for backend in ['posix','switch']:
  defs=['-D__SWITCH__'] if backend=='switch' else []
  run(['gcc','-std=gnu11',*flags,*defs,'-c',str(S/'lift_savedata.c'),'-o',str(T/'provider.o')])
  for test in (['check','regression'] if backend=='posix' else ['regression']):
   run(['gcc','-std=gnu11',*flags,*defs,'-c',str(S/(test+'.c')),'-o',str(T/'test.o')])
   exe=T/'test';run(['g++',*flags,'-no-pie',str(T/'provider.o'),str(T/'test.o'),str(T/'lift_savedata_psf.o'),str(T/'psf.o'),'-Wl,--wrap=write,--wrap=fsync,--wrap=rename','-o',str(exe)] if test=='regression' else ['g++',*flags,'-no-pie',str(T/'provider.o'),str(T/'test.o'),str(T/'lift_savedata_psf.o'),str(T/'psf.o'),'-Wl,--wrap=write,--wrap=fsync','-o',str(exe)])
   with tempfile.TemporaryDirectory(prefix='t1489-data-') as d:
    if test=='check':
     app=Path(d)/'app0/sce_sys';app.mkdir(parents=True);(app/'save_data.png').write_bytes(PIXEL)
     for m in ['write','read']:run([str(exe),m,d])
     check(d)
    else:
     for m in ['search','write','read']:run([str(exe),m,d])
     with tempfile.TemporaryDirectory(prefix='t1489-sort-') as sorting:run([str(exe),'tables',sorting])
     with tempfile.TemporaryDirectory(prefix='t1489-icon-') as icons:run([str(exe),'icons',icons])
     # Simulate interruption between backup and publication: remount recovers.
     if backend=='switch':
      for name in ['param.sfo','icon0.png']:
       f=Path(d)/'1/GamerProfile/sce_sys'/name;f.rename(str(f)+'.lift-old')
      run([str(exe),'read',d])
     dest=O/('fixtures-'+backend);shutil.copytree(Path(d)/'1',dest/'1',dirs_exist_ok=True)
   if test=='check':
    for mode in ['fixture','errors']:
     with tempfile.TemporaryDirectory(prefix='t1489-extra-') as d:
      app=Path(d)/'app0/sce_sys';app.mkdir(parents=True)
      if mode=='fixture':(app/'save_data.png').write_bytes(PIXEL);seed(d)
      else:(app/'save_data.png').mkdir()
      run([str(exe),mode,d])
      if mode=='fixture':check(d,True)
 # Baseline regression: assert it rejects actual search args and replacement.
 run(['gcc','-std=gnu11',*flags,'-D__SWITCH__','-c',str(B/'source/lift_savedata.c'),'-o',str(T/'old.o')])
 run(['g++',*flags,'-no-pie',str(T/'old.o'),str(T/'test.o'),str(T/'lift_savedata_psf.o'),str(T/'psf.o'),'-Wl,--wrap=write,--wrap=fsync,--wrap=rename','-o',str(T/'old')])
 for mode in ['search','write','icons']:
  with tempfile.TemporaryDirectory(prefix='t1489-old-') as d:
   r=subprocess.run([str(T/'old'),mode,d],capture_output=True,text=True);assert r.returncode!=0
   logs.append('BASELINE expected failure '+mode+' '+r.stderr)
commands=[]
for cmd in json.loads((E/'provider-pie-commands.json').read_text()):
 c=[v.replace(str(B/'source'),str(S)).replace(str(E/'provider-pie'),str(O/'objects')) for v in cmd];(O/'objects').mkdir(exist_ok=True);run(c);commands.append(c)
(O/'commands.json').write_text(json.dumps(commands,indent=2))
(O/'tests.log').write_text('\n'.join(logs))
patch=''
for name in ['lift_savedata.c','lift_savedata_psf.cpp','lift_savedata_psf.h']:
 patch+=''.join(difflib.unified_diff((B/'source'/name).read_text().splitlines(True),(S/name).read_text().splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(O/'delta.patch').write_text(patch)
(O/'binding.json').write_text(json.dumps({'base_provider':sha(B/'source/lift_savedata.c'),'effective_shim_object':sha(E/'sw_libc_shims.o'),'effective_nro':sha(E/'125-indirect-savedata-ME1.nro'),'interface_unchanged':sha(S/'lift_savedata.h')==sha(B/'source/lift_savedata.h'),'objects':{p.name:sha(p) for p in (O/'objects').glob('*.o')}},indent=2))
print('PASS T1489: baseline failures reproduced; directed and previous sanitizer regressions; Switch PIE objects')
