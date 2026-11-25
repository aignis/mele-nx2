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
raw=raw.replace('cntpct_el0','cntvct_el0')
(out/'libc.c').write_text(raw)
prefix='aarch64-linux-gnu-'
subprocess.run([prefix+'gcc','-c','-I'+str(r/'runtime/bare'),str(r/'runtime/bare/threads.S'),'-o',str(out/'threads.o')],check=True)
cmd=[prefix+'gcc','-static','-no-pie','-O2','-g','-pthread','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DLIFT_GENERATION_PAUSE','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-I'+str(s),'-I'+str(r/'runtime/bare'),str(r/'tests/native_guest/contract.c'),str(r/'tests/native_guest/guest.S'),str(out/'libc.c'),str(out/'threads.o'),str(s/'lift_equeue.c'),str(s/'lift_sync.c'),str(s/'lift_generation_pause.c'),str(s/'lift_2c0.c'),str(r/'runtime/bare/guest_context.c'),str(r/'runtime/bare/guest_context.S'),str(r/'runtime/bare/guest_call.S'),str(s/'lift_spin_yield.S'),'-o',str(out/'contract')]
p=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
for process in Path('/proc').iterdir():
 if not process.name.isdigit():continue
 try:first=(process/'cmdline').read_bytes().split(b'\0')[0]
 except OSError:continue
 assert b'qemu-aarch64' not in first,'QEMU occupied'
results=[]
for i in range(3):
 run=['qemu-aarch64-static','-cpu','max','-E','ME1_NATIVE_THREADS=1',str(out/'contract')]
 p=subprocess.run(run,capture_output=True,text=True,timeout=30);(out/('run'+str(i)+'.log')).write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout[-200:],p.stderr[-1200:],flush=True);assert p.returncode==0
 results.append(dict(command=run,rc=p.returncode))
(out/'results.json').write_text(json.dumps(dict(command=cmd,results=results),indent=2))
