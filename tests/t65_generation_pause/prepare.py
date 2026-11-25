from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[2]
def libc(raw,bank=True):
 raw=raw.replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
 for i in range(raw.index('{',a),len(raw)):
  if raw[i]=='{':depth+=1
  elif raw[i]=='}':
   depth-=1
   if not depth:z=i+1;break
 raw=raw[:a]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t*b){return host_sh_call(op,b);}\n'+raw[z:]
 raw=subprocess.run(['sed','-f',str(root/'runtime/host/host_libc_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout.replace('cntpct_el0','cntvct_el0')
 return raw+("\nvoid t65_fios_seed(int fd){fios_handles[1]=(fios_handle){.used=1,.file=-1,.shfd=fd,.pos=0,.size=4096};}\nint t65_fios_try_lock(void){int ok=lift_mutex_try_lock(&fios_lock);if(ok)lift_mutex_unlock(&fios_lock);return ok;}\nuint64_t t65_fios_position(void){return fios_handles[1].pos;}\n" if bank else "")
