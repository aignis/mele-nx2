from pathlib import Path
import subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2393';e=R/'out/t2385-f4-thor/thor.elf'
nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(e)],text=True)
print('\n'.join(x for x in nm.splitlines() if any(t in x for t in ['shim_dispatch','shim_call','hle_dispatch','pf_bridge','libc_dispatch'])))
for n in ['me1_native_main_start','native_pthread_entry','pf_bridge','__pthread_mutex_lock','__pthread_mutex_unlock_usercnt']:
 t=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble='+n,str(e)],text=True);(O/(n+'.txt')).write_text(t)
 print(n,'\n'.join(x for x in t.splitlines() if any(i in x for i in ['ldar','stlr','ldax','stlx','pthread','call_guest','lift_guest','me1_thread'] ))[:1700])
