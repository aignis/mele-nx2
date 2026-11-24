from pathlib import Path
import subprocess,json,sys,resource
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
arch='aarch64' if '--aarch64' in sys.argv[2:] else 'host'
raw=(r/'runtime/bare/libc_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
for i in range(raw.index('{',a),len(raw)):
 if raw[i]=='{':depth+=1
 elif raw[i]=='}':
  depth-=1
  if not depth:z=i+1;break
raw=raw[:a]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b); }\n'+raw[z:]
# Host helper patch owns platform differences; no substitute synchronization implementation.
raw=subprocess.run(['sed','-f',str(r/'runtime/host/host_libc_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout
raw=raw.replace('cntpct_el0','cntvct_el0')
(out/'libc.c').write_text(raw)
cmd=[('aarch64-linux-gnu-gcc' if arch=='aarch64' else 'gcc'),'-O2','-g','-pthread','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-I'+str(s),'-I'+str(r/'runtime/bare'),str(r/'tests/native_waits/contract.c'),str(out/'libc.c'),str(s/'lift_equeue.c'),str(s/'lift_sync.c'),str(s/'lift_2c0.c'),str(r/'runtime/bare/guest_context.c'),'-o',str(out/'contract')]
if arch=='aarch64':cmd+=['-static','-no-pie']
p=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
results=[]
for i in range(3):
 p=subprocess.run((['qemu-aarch64-static','-cpu','max'] if arch=='aarch64' else [])+[str(out/'contract')],capture_output=True,text=True,timeout=30);(out/('run'+str(i)+'.log')).write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout[-200:],p.stderr[-1000:],flush=True);assert p.returncode==0
 results.append(dict(run=i,rc=p.returncode))
(out/'results.json').write_text(json.dumps(dict(command=cmd,results=results),indent=2))
