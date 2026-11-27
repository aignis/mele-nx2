from pathlib import Path
import subprocess,json,hashlib,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=True)
pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';lib=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a')
c=[pre+'gcc','-O2','-D__SWITCH__','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-mno-outline-atomics','-c',str(r/'runtime/switch/source/ouncevk_channel_tap.c'),'-o',str(o/'tap.o')];subprocess.run(c,check=True)
c=[pre+'gcc','-nostdlib','-r',str(o/'tap.o'),'-Wl,--whole-archive',str(lib),'-Wl,--no-whole-archive','-L/opt/devkitpro/libnx/lib','-lnx','-Wl,--wrap=nvIoctl,--wrap=nvIoctl2,-Map='+str(o/'real-link.map'),'-o',str(o/'real-link.o')]
(o/'command.json').write_text(json.dumps(c));subprocess.run(c,check=True)
s=subprocess.check_output([pre+'nm',str(o/'real-link.o')],text=True);(o/'real-link.nm').write_text(s)
assert ' U __real_nvIoctl' not in s
for name in ['nvIoctl','nvIoctl2','__wrap_nvIoctl','__wrap_nvIoctl2']:assert ' T '+name+'\n' in s
for name in ['channel_health','submit_once_endpoint']:
 sec='.text.nvkmd_nvgpu_native_'+name
 s=subprocess.check_output([pre+'objdump','-dr','-j',sec,str(o/'real-link.o')],text=True);(o/(name+'.disasm')).write_text(s)
 assert ('__wrap_nvIoctl2' if name.startswith('submit') else '__wrap_nvIoctl') in s
s=subprocess.check_output([pre+'objdump','-dr','-j','.text',str(o/'real-link.o')],text=True);ls=s.splitlines();kept=[]
for i,l in enumerate(ls):
 if l.endswith('>:') and '<__wrap_nvIoctl' in l:
  j=i+1
  while j<len(ls) and not(ls[j].endswith('>:') and '<' in ls[j]):j+=1
  kept.extend(ls[i:j])
s='\n'.join(kept);(o/'wrapper.disasm').write_text(s);assert 'CALL26\tnvIoctl' in s and 'CALL26\tnvIoctl2' in s
# Production make integration: videocore includes tap object; common graphics flags wrap both APIs.
s=(r/'runtime/switch/Makefile.runtime-lift').read_text()
assert 'lift_profile_integration.o ouncevk_channel_tap.o' in s and 'LDFLAGS += -Wl,--wrap=nvIoctl,--wrap=nvIoctl2' in s
print('REAL_OUNCEVK_TO_TAP_TO_LIBNX_PASS; relocatable link, no NRO; unresolved libc/session symbols expected')
