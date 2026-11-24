#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,re,sys
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
raw=(r/'runtime/bare/libc_shims.c').read_text().lstrip('\ufeff').replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
for i in range(raw.index('{',a),len(raw)):
 if raw[i]=='{':depth+=1
 elif raw[i]=='}':
  depth-=1
  if not depth:z=i+1;break
raw=raw[:a]+'extern int64_t nro_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return nro_sh_call(op,b);}\n'+raw[z:]
raw=subprocess.run(['sed','-f',str(r/'runtime/host/host_libc_patch.sed'),'-f',str(r/'runtime/host/host_io_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout
raw='#include <stdint.h>\n#include <string.h>\n#define ME1_HOST_ROOT "sdmc:/me1/ME1/"\n'+raw;(out/'sw_libc_shims.c').write_text(raw)
reports=[]
for name,source in [('sw_libc_shims',out/'sw_libc_shims.c'),('lift_threads',s/'lift_threads.c'),('lift_nro_io',s/'lift_nro_io.c'),('lift_sync',s/'lift_sync.c')]:
 obj=out/(name+'.o');cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-O2','-g','-ffunction-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-fshort-wchar','-D__SWITCH__','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-I'+str(s),'-I'+str(r/'runtime/bare'),'-c',str(source),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/(name+'.log')).write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError('BUILD '+name)
 dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(obj)],text=True);(out/(name+'.dis')).write_text(dis)
 forbidden={n:len(re.findall(r'\b'+n+r'\b',dis,re.I)) for n in ['axflag','xaflag','cntvct_el0','gcspr_el0','tpidr2_el0']};forbidden['mrs_tpidr_el0']=len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b',dis,re.I));assert not any(forbidden.values())
 reports.append(dict(name=name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),command=cmd,forbidden=forbidden));print(name,'PASS',flush=True)
(out/'manifest.json').write_text(json.dumps(reports,indent=2)+'\n')
