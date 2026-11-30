from pathlib import Path
import shutil,subprocess,tempfile,difflib,hashlib,json
HERE=Path(__file__).parent;O=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');S=O/'source';S.mkdir(exist_ok=True)
for n in ['lift_savedata.c','lift_savedata.h','check.c']:
 p=HERE/n
 if p.exists() and p.resolve()!=(S/n).resolve():shutil.copy2(p,S/n)
b=(O/'reference/sw_libc_shims.c').read_text();s=b.replace('#include "hle_call.h"','#include "hle_call.h"\n#include "lift_savedata.h"');anchor='    if (!name) return 0;';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n    uint64_t savedata_result;\n    if(lift_savedata_hle(name,a,guest,GUEST_SIZE,&savedata_result))return savedata_result;');(S/'sw_libc_shims.c').write_text(s)
(O/'delta.patch').write_text(''.join(difflib.unified_diff(b.splitlines(True),s.splitlines(True),fromfile='a/sw_libc_shims.c',tofile='b/sw_libc_shims.c')))
cmd=['gcc','-std=gnu11','-O1','-g','-pthread','-fsanitize=address,undefined',str(S/'lift_savedata.c'),str(S/'check.c'),'-o','/tmp/t1458-check'];subprocess.run(cmd,check=True)
logs=[]
with tempfile.TemporaryDirectory(prefix='t1458-') as d:
 for mode in ['write','read']:
  r=subprocess.run(['/tmp/t1458-check',mode,d],capture_output=True,text=True);logs.append(mode+'\n'+r.stdout+r.stderr);assert r.returncode==0,r.stderr
cross=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-D__SWITCH__','-D__SWITCH2__','-mcpu=cortex-a78c+crypto','-mno-outline-atomics','-I/opt/devkitpro/libnx/include','-c',str(S/'lift_savedata.c'),'-o',str(O/'lift_savedata.o')]
r=subprocess.run(cross,capture_output=True,text=True);(O/'switch-compile.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
(O/'switch-command.json').write_text(json.dumps(cross,indent=2))
(O/'pc-tests.log').write_text('\n'.join(logs));(O/'verification.json').write_text(json.dumps(dict(status='PROVISIONAL',kernel_persistence='PASS, distinct writer/reader processes, real /savedata0 path',sanitizers='ASan/UBSan',fios='NOT VALIDATED; all FIOS calls unhandled, no kernel error/descriptor sharing; 10 no-side-effect checks PASS',integration='NOT PERFORMED',switch='AArch64 object compilation only, PASS',dialog='explicit response, selection validation, cancel and progress lifecycle PASS',isolation='PC final and intermediate symlink escape tests PASS'),indent=2));print('PASS kernel persistence, provisional package only')
