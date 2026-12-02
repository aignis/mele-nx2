from pathlib import Path
import json,subprocess,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/arm64-dead-nzcv-bank';E=O/'async-evidence';I=O.parent/'I02-quota-native';v=json.loads((I/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path']
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);b,secs,sy,ph=ns['read'](elf)
for name in ['__libnx_exception_entry','__libnx_exception_returnentry','pf_bridge','pf_activate','_shim_sigaction','_shim_signal','_shim_sceKernelInstallExceptionHandler','_shim_sceKernelRaiseException']:
 if name not in sy:continue
 addr,size=sy[name][3:5]
 if name=='__libnx_exception_entry':size=sy['__libnx_exception_entry_end'][3]-addr+4
 else:size=size or 128
 text=subprocess.check_output(['llvm-objdump-19','-d','--start-address='+str(addr),'--stop-address='+str(addr+size),str(elf)]).decode();(E/(name+'.dis')).write_text(text)
 if name in ['_shim_sigaction','_shim_signal','__libnx_exception_entry']:print(text)
x=sy['__nx_exception_ignoredebug'];print('ignoredebug symbol',x,'section',[(n,s[1],s[2]) for n,s in secs.items() if s[3]<=x[3]<s[3]+s[5]])
