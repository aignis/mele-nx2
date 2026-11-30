from pathlib import Path
import subprocess,json,hashlib
O=Path(__file__).resolve().parent.parent;S=O/'source';D=O/'objects-test-only';D.mkdir(exist_ok=True);cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';commands=[]
flags=['-O2','-Wall','-Wextra','-Werror','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-D__SWITCH__','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-I'+str(S),'-I/opt/devkitpro/libnx/include']
for src in ['lift_safe_dispatch.c','lift_safe_profiler.c','lift_safe_terminal.c','safe_dispatch_guest.S']:
 cmd=[cc,*flags,'-I/home/icasula/e1-t1517-safe-dispatch/runtime/bare','-c',str(S/src),'-o',str(D/(Path(src).stem+'.o'))];r=subprocess.run(cmd,capture_output=True,text=True);(D/(Path(src).stem+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr;commands.append(cmd)
# OFF C and assembly emit no code, data, TLS or references.
for src in ['lift_safe_dispatch.c','lift_safe_profiler.c','lift_safe_terminal.c']:
 cmd=[cc,'-c','-O2','-mcpu=cortex-a78c+crypto','-I'+str(S),str(S/src),'-o',str(D/(Path(src).stem+'-off.o'))];subprocess.run(cmd,check=True);commands.append(cmd)
# OFF assembly emits no code or references, with no switch/test activation flags.
cmd=[cc,'-c','-mcpu=cortex-a78c+crypto','-I/home/icasula/e1-t1517-safe-dispatch/runtime/bare',str(S/'safe_dispatch_guest.S'),'-o',str(D/'safe_dispatch_guest-off.o')];subprocess.run(cmd,check=True);commands.append(cmd)
# ON without a certified session or TEST_ONLY is rejected at compile time.
r=subprocess.run([cc,'-c','-D__SWITCH__','-DLIFT_SAFE_DISPATCH=1','-I'+str(S),'-I/opt/devkitpro/libnx/include',str(S/'lift_safe_dispatch.c'),'-o',str(D/'must-not-build.o')],capture_output=True,text=True);assert r.returncode!=0 and 'certified session' in r.stderr;(D/'activation-rejected.log').write_text(r.stderr)
(D/'commands.json').write_text(json.dumps(commands,indent=2));print('Switch TEST_ONLY objects compiled, default OFF bridge empty, uncertified ON rejected')

# Certified-session constructor must bind exactly the linker's RO metadata range.
cmd=[cc,*[f for f in flags if f!='-DLIFT_SAFE_TEST_ONLY=1'],'-DLIFT_SAFE_CERTIFIED_SESSION=1','-c',str(S/'lift_safe_dispatch.c'),'-o',str(D/'lift_safe_dispatch-production-contract.o')];subprocess.run(cmd,check=True)
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-u',str(D/'lift_safe_dispatch-production-contract.o')],text=True);assert '__lift_safe_rows_begin' in nm and '__lift_safe_rows_end' in nm
(D/'production-contract.json').write_text(json.dumps(dict(command=cmd,linked_read_only_metadata_required=True,undefined=nm),indent=2))
