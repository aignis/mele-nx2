from pathlib import Path
import subprocess,json,sys,resource
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
raw=(r/'runtime/bare/libc_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
for i in range(raw.index('{',a),len(raw)):
 if raw[i]=='{':depth+=1
 elif raw[i]=='}':
  depth-=1
  if not depth:z=i+1;break
raw=raw[:a]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b); }\n'+raw[z:]
# Host helper patch owns platform differences; no substitute synchronization implementation.
raw=subprocess.run(['sed','-f',str(r/'runtime/host/host_libc_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout
(out/'libc.c').write_text(raw)
commands=[]
base=['gcc','-O2','-g','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-I'+str(out),'-I'+str(s),'-I'+str(r/'runtime/bare')]
# Include selection only substitutes the baseline runtime for the benchmark.
contract=(r/'tests/e1_b6/contract.c').read_text()
(out/'contract.c').write_text(contract)
parent=subprocess.check_output(['git','-C',str(r),'show','591a7b98:runtime/switch/source/lift_threads.c'])
(out/'parent_threads.c').write_bytes(parent)
(out/'parent_contract.c').write_text(contract.replace('#include "lift_threads.c"','#include "parent_threads.c"'))
def run(cmd,label,timeout=120,env=None):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout,env=env);(out/(label+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(cmd=list(map(str,cmd)),rc=p.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,p.returncode,p.stdout[-1500:],flush=True);assert p.returncode==0,p.stderr[-3000:]
for mode in ['host','san','delta','parent']:
 flags=[] if mode in ['delta','parent'] else ['-DLIFT_SYNC_CHECKS']
 if mode=='san':flags+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie']
 c=out/('parent_contract.c' if mode=='parent' else 'contract.c');exe=out/mode
 run(base+flags+[str(c),str(out/'libc.c'),str(s/'lift_equeue.c'),str(s/'lift_sync.c'),str(r/'runtime/bare/guest_context.c'),'-Wl,--wrap=pthread_mutex_lock','-o',str(exe)],mode+'-build')
 if mode in ['host','san']:run([exe],mode+'-contract')
 if mode in ['delta','parent']:
  for n in [1,8]:
   for rep in range(3):run([exe,'bench',str(n)],mode+'-bench-'+str(n)+'-'+str(rep))
