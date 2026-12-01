from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/128b-driver-profile');B=O.parent/'128-normandy-profile-runtime';D=O.parent/'121-memory-recovery-prepared/driver/include'
O.mkdir(exist_ok=True);(O/'objects').mkdir(exist_ok=True)
cmd=next(c for c in json.loads((B/'compile-commands.json').read_text()) if any(x.endswith('/switch_capture.c') for x in c))
cmd=[x.replace('/home/icasula/e2-t1510-normandy',str(R)) for x in cmd];cmd.insert(1,'-I'+str(D));cmd[cmd.index('-o')+1]=str(O/'objects/switch_capture.c.o')
(O/'compile-commands.json').write_text(json.dumps([cmd],indent=2))
with (O/'compile.log').open('w') as f:subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT,check=True)
lib=O/'libguest_profiler_switch.a';shutil.copy2(B/lib.name,lib)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(lib),str(O/'objects/switch_capture.c.o')],check=True)
for target,compiler,runner in [('host','cc',[]),('qemu','aarch64-linux-gnu-gcc',['qemu-aarch64-static'])]:
 exe=O/('test-'+target);c=[compiler,'-std=c11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-I'+str(D),'-I'+str(R/'runtime/switch/profiler'),str(R/'scripts/t1583/test.c'),str(R/'runtime/switch/profiler/capture.c'),'-o',str(exe)]
 subprocess.run(c,check=True)
 result=subprocess.run(runner+[str(exe)],capture_output=True,text=True,check=True);(O/('test-'+target+'.log')).write_text(result.stdout);print(target,result.stdout.strip())
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
members=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();unchanged=[]
for m in members:
 a=subprocess.check_output([ar,'p',str(B/lib.name),m]);b=subprocess.check_output([ar,'p',str(lib),m]);assert (a==b)==(m!='switch_capture.c.o');unchanged.append({'member':m,'sha256':hashlib.sha256(b).hexdigest(),'unchanged':a==b})
(O/'archive-members.json').write_text(json.dumps(unchanged,indent=2));print('archive single-member delta PASS')
