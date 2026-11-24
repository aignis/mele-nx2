"""Compile the trace sink/consumer with production Switch O2 and audit exported C ABI."""
from pathlib import Path
import subprocess,json,hashlib,sys
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False);commands=[]
def run(c):
 c=list(map(str,c));p=subprocess.run(c,cwd=r,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);commands.append({'command':c,'rc':p.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==0,p.stdout[-3000:];return p.stdout
run(['python3','scripts/lift_session_build.py','prepare','--header',out/'lift_build_identity.h'])
flags=['-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-fPIE','-D__SWITCH__','-DLIFT_VIDEOCORE','-DLIFT_GFX=1','-DME1_NRO_FILELIST','-DME1_AUDIO','-DLIFT_STOP=0','-DLIFT_FAULT=0','-DLIFT_TRACE_FULL=0','-DLIFT_TRACE_RING=1','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-Iruntime/switch/source','-Iruntime/bare','-I'+str(out)]
hashes={};counts={}
for name in ['lift_session','lift_nro_io','lift_profile_integration','runtime_lift','lift_2c0']:
 obj=out/(name+'.o');log=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc',*flags,'-c',r/('runtime/switch/source/'+name+'.c'),'-o',obj]);(out/(name+'.compile.log')).write_text(log);assert 'redefined' not in log
 asm=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',obj]).lower();bad={s:asm.count(s) for s in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']};assert not any(bad.values()),bad;counts[name]=bad;hashes[name]=hashlib.sha256(obj.read_bytes()).hexdigest()
syms=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',out/'lift_session.o']);(out/'symbols.txt').write_text(syms)
for name in ['attach','emit','snapshot','flush']:assert syms.count(' lift_session_trace_'+name+'\n')==1
(out/'object-hashes.json').write_text(json.dumps(hashes,indent=2)+'\n');(out/'isa.json').write_text(json.dumps(counts,indent=2)+'\n');(out/'sizes.txt').write_text(run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-size',*out.glob('*.o')]))
print('TRACE_SINK_DEVKITA64_O2_C_ABI_ISA_PASS MRS_TPIDR_EL0=0')
