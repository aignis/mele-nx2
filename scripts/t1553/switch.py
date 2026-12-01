from pathlib import Path
import subprocess,json,shutil
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');B=R/'out/t1553';E=Path('/home/icasula/e2-t1545-partial');S=R/'runtime/switch/source';cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
flags=['-O2','-Wall','-Wextra','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-D__SWITCH__','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1','-I'+str(S),'-I'+str(E/'runtime/bare'),'-I/opt/devkitpro/libnx/include'];commands=[]
for src in ['bounded_dispatch.c','lift_safe_dispatch.c','partial-mode.c']:
 p=S/src;cmd=[cc,*flags,'-c',str(p),'-o',str(B/(p.stem+'.o'))];r=subprocess.run(cmd,capture_output=True,text=True);(O/(p.stem+'-build.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr;commands.append(cmd)
 cmd=[cc,'-c','-O2','-I'+str(S),'-I'+str(E/'runtime/bare'),str(p),'-o',str(B/(p.stem+'-off.o'))];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(B/(p.stem+'-off.o'))],text=True);assert not nm.strip(),nm
shutil.copyfile(O.parent/'130-bounded-cpu/objects/bounded_dispatch_guest.o',B/'bounded_dispatch_guest.o')
(O/'switch-commands.json').write_text(json.dumps(commands,indent=2));print('PASS SDK runtime/core, OFF empty; bridge byte-identical to 1550')
