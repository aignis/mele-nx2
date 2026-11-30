from pathlib import Path
import shutil,subprocess,tempfile,difflib,hashlib,json
HERE=Path(__file__).parent;O=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');S=O/'source';S.mkdir(exist_ok=True)
for n in ['lift_savedata.c','lift_savedata.h','lift_savedata_psf.cpp','lift_savedata_psf.h','check.c']:
 p=HERE/n
 if p.exists() and p.resolve()!=(S/n).resolve():shutil.copy2(p,S/n)
if (HERE/'psf_upstream').exists():shutil.copytree(HERE/'psf_upstream',S/'psf_upstream',dirs_exist_ok=True)
if (HERE/'base122_headers').exists():shutil.copytree(HERE/'base122_headers',S/'base122_headers',dirs_exist_ok=True)
b=(O/'reference/sw_libc_shims.c').read_text();s=b.replace('#include "hle_call.h"','#include "hle_call.h"\n#include "lift_savedata.h"');anchor='    if (!name) return 0;';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n    uint64_t savedata_result;\n    if(lift_savedata_hle(name,a,guest,GUEST_SIZE,&savedata_result))return savedata_result;');(S/'sw_libc_shims.c').write_text(s)
(O/'delta.patch').write_text(''.join(difflib.unified_diff(b.splitlines(True),s.splitlines(True),fromfile='a/sw_libc_shims.c',tofile='b/sw_libc_shims.c')))
flags=['-O1','-g','-pthread','-fsanitize=address,undefined']
for n in ['lift_savedata.c','check.c']:
 subprocess.run(['gcc','-std=gnu11',*flags,'-c',str(S/n),'-o','/tmp/t1458-'+n+'.o'],check=True)
for n in ['lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
 subprocess.run(['g++','-std=c++23',*flags,'-I'+str(S/'psf_upstream'),'-c',str(S/n),'-o','/tmp/t1458-'+Path(n).name+'.o'],check=True)
subprocess.run(['g++',*flags,'/tmp/t1458-lift_savedata.c.o','/tmp/t1458-check.c.o','/tmp/t1458-lift_savedata_psf.cpp.o','/tmp/t1458-psf.cpp.o','-Wl,--wrap=write,--wrap=fsync','-o','/tmp/t1458-check'],check=True)
import sys
sys.path.insert(0,str(HERE))
from fixtures import PIXEL,seed,check
logs=[]
with tempfile.TemporaryDirectory(prefix='t1458-') as d:
 app=Path(d)/'app0/sce_sys';app.mkdir(parents=True);(app/'save_data.png').write_bytes(PIXEL)
 for mode in ['write','read']:
  r=subprocess.run(['/tmp/t1458-check',mode,d],capture_output=True,text=True);logs.append(mode+'\n'+r.stdout+r.stderr);assert r.returncode==0,r.stderr
 check(d)
with tempfile.TemporaryDirectory(prefix='t1466-independent-') as d:
 app=Path(d)/'app0/sce_sys';app.mkdir(parents=True);(app/'save_data.png').write_bytes(PIXEL);seed(d)
 r=subprocess.run(['/tmp/t1458-check','fixture',d],capture_output=True,text=True);logs.append('independent PSF fixture\n'+r.stdout+r.stderr);assert r.returncode==0,r.stderr;check(d,True)
with tempfile.TemporaryDirectory(prefix='t1466-errors-') as d:
 app=Path(d)/'app0/sce_sys/save_data.png';app.mkdir(parents=True)
 r=subprocess.run(['/tmp/t1458-check','errors',d],capture_output=True,text=True);logs.append('errors\n'+r.stdout+r.stderr);assert r.returncode==0,r.stderr
crossflags=['-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-D__SWITCH__','-D__SWITCH2__','-mcpu=cortex-a78c+crypto','-mno-outline-atomics','-I/opt/devkitpro/libnx/include','-I'+str(S/'psf_upstream')]
commands=[];crosslog=[]
for n in ['lift_savedata.c','lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
 cpp=n.endswith('.cpp');cross=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'+('g++' if cpp else 'gcc'),'-std='+('c++23' if cpp else 'gnu11'),*crossflags,'-c',str(S/n),'-o',str(O/(Path(n).stem+'.o'))]
 commands.append(cross);r=subprocess.run(cross,capture_output=True,text=True);crosslog.append(r.stdout+r.stderr);assert r.returncode==0,r.stderr
cross=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-std=gnu11','-O2','-D__SWITCH__','-D__SWITCH2__','-mcpu=cortex-a78c+crypto','-mno-outline-atomics','-I/opt/devkitpro/libnx/include','-I'+str(S/'base122_headers/runtime/bare'),'-I'+str(S/'base122_headers/runtime/switch/source'),'-c',str(S/'sw_libc_shims.c'),'-o',str(O/'sw_libc_shims.o')]
commands.append(cross);r=subprocess.run(cross,capture_output=True,text=True);crosslog.append(r.stdout+r.stderr);assert r.returncode==0,r.stderr
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
assert ' U lift_savedata_hle' in subprocess.check_output([P+'nm',str(O/'sw_libc_shims.o')],text=True)
assert ' T lift_savedata_hle' in subprocess.check_output([P+'nm',str(O/'lift_savedata.o')],text=True)
shutil.copy2(S/'lift_savedata.h',O/'lift_savedata.h')
(O/'switch-compile.log').write_text(''.join(crosslog));(O/'switch-command.json').write_text(json.dumps(commands,indent=2))
(O/'pc-tests.log').write_text('\n'.join(logs));(O/'verification.json').write_text(json.dumps(dict(status='PASS, T1474 kernel fixture scope only',kernel_persistence='PASS, mode 0x32, Open 0x601, Write, SaveIcon, Close, new process reads identical bytes',sanitizers='ASan/UBSan',fios='NOT VALIDATED; all FIOS calls unhandled, no kernel error/descriptor sharing; 10 no-side-effect checks PASS',integration='NOT PERFORMED; static guest path per T1464; no game run or console validation',switch='AArch64 object compilation only, PASS',dialog='explicit response, selection validation, cancel and progress lifecycle PASS',isolation='PC final and intermediate symlink escape tests PASS'),indent=2));print('PASS T1474: kernel path, COPY_ICON, PSF fixture, errors, 4 Switch objects; no NRO')
