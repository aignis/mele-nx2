from pathlib import Path
import json,subprocess,struct,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache';E=O/'final-gate-evidence-t1846'
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);v=json.loads((O/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path'];b,s,y,p=ns['read'](elf)
names=['__nx_dynamic','__libc_init_array','svcSetMemoryAttribute','svcMapMemory','svcUnmapMemory','svcMapPhysicalMemory','svcSetMemoryPermission','virtmemSetup','__libnx_initheap']
info={n:y[n] for n in names+['__bss_start__','__bss_end__','__bss_start','__bss_end','__nx_mod0'] if n in y}
for name in names:
 if name not in y:continue
 a=y[name][3];size=y[name][4]
 if not size:size=512
 with (E/(name+'.dis')).open('w') as f:subprocess.run(['/usr/bin/llvm-objdump-19','-d','--start-address='+str(a),'--stop-address='+str(a+size),str(elf)],stdout=f,check=True)
# Executable landing of _start includes BSS clear and relocation/init order, unlike zero-size symbol alone.
with (E/'start-landing.dis').open('w') as f:subprocess.run(['/usr/bin/llvm-objdump-19','-d','--start-address=128','--stop-address=256',str(elf)],stdout=f,check=True)
(E/'loader-symbols.json').write_text(json.dumps(info,indent=2));print('LOADER_EXCERPTS_READY',len(info))
