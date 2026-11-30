from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[2];T=R/'tests/t1256';O=R/'out/t1256';S=R/'runtime/switch/source';O.mkdir(parents=True,exist_ok=True)
for mode,cc,flags,runner in [('host','gcc',['-fsanitize=address,undefined','-g'],[]),('qemu','aarch64-linux-gnu-gcc',['-static','-O2'],['qemu-aarch64-static'])]:
 cmd=[cc,'-Wall','-Wextra','-Werror','-D__SWITCH__','-I'+str(T/'mock'),'-I'+str(S),str(T/'test.c'),str(S/'lift_registered_cpu.c'),'-o',str(O/('test-'+mode))]+flags
 subprocess.run(cmd,check=True)
 out=subprocess.check_output(runner+[str(O/('test-'+mode))],text=True);(O/(mode+'.log')).write_text(out);print(mode,out.strip())

subprocess.run(['gcc','-Wall','-Wextra','-Wno-missing-field-initializers','-I'+str(S),str(T/'overlay_test.c'),str(S/'lift_overlay.c'),'-o',str(O/'test-overlay')],check=True)
out=subprocess.check_output([str(O/'test-overlay')],text=True);(O/'overlay.log').write_text(out);print(out.strip())
