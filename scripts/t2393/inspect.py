from pathlib import Path
import subprocess,json,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2393';O.mkdir(exist_ok=True)
exe=R/'out/t2385-f4-thor/thor.elf'
nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(exe)],text=True)
print('\n'.join(x for x in nm.splitlines() if re.search(r'(native|thread_create|threads_init|threads_activate|lift_mutex|me1_hle)',x))[:7000])
for n in ['me1_threads_init','me1_thread_create','me1_thread_launch','me1_native_threads_enabled','me1_threads_activate_main','me1_wait_concurrent','main','lift_native_enabled','lift_native_1core_enabled','lift_native_2core_enabled']:
 t=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble='+n,str(exe)],text=True);(O/(n+'.txt')).write_text(t)
 print(n, len(t), '\n'.join(x for x in t.splitlines() if re.search(r'\b(bl|blr|cbz|cbnz|tbz|tbnz|ldar|stlr)\b',x))[:2200])
