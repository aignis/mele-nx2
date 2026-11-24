
from pathlib import Path
import subprocess,json,sys,hashlib,os
p=Path(__file__).resolve().parents[2];src=p/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(exist_ok=False);commands=[]
def run(cmd,label,cwd=None):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,cwd=cwd or out,capture_output=True,text=True);(out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,cwd=str(cwd or out),rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,flush=True);assert r.returncode==0,(r.stdout+r.stderr)[-3000:];return r.stdout
raw=(p/'runtime/bare/libc_shims.c').read_text().lstrip('\ufeff').replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
for i in range(raw.index('{',a),len(raw)):
 if raw[i]=='{':depth+=1
 elif raw[i]=='}':
  depth-=1
  if not depth:z=i+1;break
raw=raw[:a]+'extern int64_t nro_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return nro_sh_call(op,b);}\n'+raw[z:]
raw=subprocess.run(['sed','-f',str(p/'runtime/host/host_libc_patch.sed'),'-f',str(p/'runtime/host/host_io_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout
(out/'libc.c').write_text('#include <stdint.h>\n#include <string.h>\n#define ME1_HOST_ROOT "sdmc:/me1/ME1/"\n'+raw)
make=out/'make';make.mkdir();run(['make','-C',p/'runtime/host','BUILD='+str(make),make/'sw_gnm_driver.c'],'generate-gnm')
(out/'gnm.c').write_text((make/'sw_gnm_driver.c').read_text().replace('cntvct_el0','cntpct_el0'))
# Apply the identical existing Switch timer policy to the non-queue raw walker test.
(out/'raw-gnm-switch.c').write_text((p/'runtime/bare/gnm/gnm_driver.c').read_text().replace('cntvct_el0','cntpct_el0'))
(out/'lift_build_identity.h').write_text('#define LIFT_BUILD_ID "t22-sdk-audit-only"\n')
pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';objs=[]
names=['lift_sync','lift_threads','lift_equeue','lift_pm4_queue','lift_videoout','lift_heap','lift_render_job','lift_videocore_bridge','lift_hle_io','lift_nro_io']
for checks in [False,True]:
 folder=out/('on' if checks else 'off');folder.mkdir()
 flags=['-O2','-g','-std=gnu11','-fshort-wchar','-ffunction-sections','-fdata-sections','-fPIE','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-D__SWITCH__','-I/opt/devkitpro/libounce/include','-I'+str(src),'-I'+str(out),'-I'+str(p/'runtime/bare'),'-I'+str(p/'runtime/bare/gnm')]+(['-DLIFT_SYNC_CHECKS'] if checks else [])
 units=[(name,src/(name+'.c')) for name in names]+[('libc',out/'libc.c'),('gnm',out/'gnm.c')]
 for name,source in units:
  obj=folder/(name+'.o');run([pre+'gcc',*flags,'-c',source,'-o',obj],folder.name+'-'+name);objs.append(obj)
 # Raw driver wrappers/recursive walker compile too, not only generated platform copy.
 obj=folder/'raw-gnm.o';run([pre+'gcc',*flags,'-c',out/'raw-gnm-switch.c','-o',obj],folder.name+'-raw-gnm');objs.append(obj)
lib=Path('/opt/devkitpro/libounce/lib/libounce.a');(out/'readtp.o').write_bytes(subprocess.check_output([pre+'ar','p',str(lib),'readtp.o']));objs.append(out/'readtp.o')
run([pre+'ar','rcs',out/'b4.a',*objs],'archive-for-audit');run(['python3',p/'scripts/t8b_audit_switch_tls.py',out/'b4.a',out/'isa.json','--require-clean'],'isa')
(out/'hashes.json').write_text(json.dumps({str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in objs},indent=2))
