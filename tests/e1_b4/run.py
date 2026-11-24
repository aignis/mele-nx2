
from pathlib import Path
import subprocess,json,sys,resource
p=Path(__file__).resolve().parents[2];src=p/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));commands=[];arm="--aarch64" in sys.argv
def run(cmd,label,negative=False):
 cmd=list(map(str,cmd))
 if arm:
  if cmd[0]=='gcc':cmd[0]='aarch64-linux-gnu-gcc';cmd.insert(1,'-static')
  elif cmd[0].startswith(str(out)+'/'):cmd=['qemu-aarch64-static','-cpu','max',*cmd]
 r=subprocess.run(cmd,cwd=out,capture_output=True,text=True,timeout=120);(out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,rc=r.returncode,negative=negative));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,flush=True);assert r.returncode==(-6 if negative else 0),(r.stdout+r.stderr)[-3000:]
def libc(raw):
 raw=raw.lstrip('\ufeff').replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
 for i in range(raw.index('{',a),len(raw)):
  if raw[i]=='{':depth+=1
  elif raw[i]=='}':
   depth-=1
   if not depth:z=i+1;break
 raw=raw[:a]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b);}\n'+raw[z:]
 return subprocess.run(['sed','-f',str(p/'runtime/host/host_libc_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout
flags=['-O1','-g','-pthread','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DME1_EXECUTE_ONCE_TEST','-I'+str(src),'-I'+str(p/'runtime/bare')]
s=libc((p/'runtime/bare/libc_shims.c').read_text());s+='\nint b4_classify(const char*n){LiftMutex*m=service_lock(n);return m==&misc_service_lock?1:m?2:0;}\nunsigned b4_depth(const char*n){LiftMutex*m=service_lock(n);if(!m)return 0;return m->service_owner.depth;}\n';(out/'libc.c').write_text(s)
for san in ([False] if arm else [False,True]):
 label='san' if san else 'host';extra=['-fsanitize=address,undefined'] if san else []
 run(['gcc',*flags,*extra,p/'tests/e1_b4/owner.c',src/'lift_sync.c','-o',out/(label+'-owner')],label+'-owner-build')
 run([out/(label+'-owner')],label+'-owner');run([out/(label+'-owner'),'conflict'],label+'-owner-negative',True)
 run(['gcc',*flags,*extra,p/'tests/e1_b4/hle.c',out/'libc.c',src/'lift_sync.c',src/'lift_2c0.c',p/'runtime/bare/guest_context.c','-o',out/(label+'-hle')],label+'-hle-build');run([out/(label+'-hle')],label+'-hle')
# Parent control: enable ONLY the old once callback on host, do not replace its algorithm.
s=subprocess.check_output(['git','show','591a7b98:runtime/bare/libc_shims.c'],cwd=p,text=True);a=s.index('    if (str_eq(name, "_ZSt13_Execute_once');b=s.index('    /* narrow strings */',a);part=s[a:b].replace('#if defined(__aarch64__)','#if defined(__aarch64__) || defined(ME1_EXECUTE_ONCE_TEST)');s=s[:a]+part+s[b:];(out/'parent-libc.c').write_text(libc(s))
run(['gcc',*flags,'-DB4_ONCE_NEGATIVE',p/'tests/e1_b4/hle.c',out/'parent-libc.c',src/'lift_sync.c',src/'lift_2c0.c',p/'runtime/bare/guest_context.c','-o',out/'old-once'],'parent-once-build');run([out/'old-once'],'parent-once-negative',True)

# Generate via the REAL host Makefile leaf rule (no link/NRO or QEMU).
root=out/'make';root.mkdir()
run(['make','-C',p/'runtime/host','BUILD='+str(root),root/'sw_gnm_driver.c'],'gnm-generate')
s=(root/'sw_gnm_driver.c').read_text();a=s.index('static int64_t sh_unused(');depth=0
for i in range(s.index('{',a),len(s)):
 if s[i]=='{':depth+=1
 elif s[i]=='}':
  depth-=1
  if not depth:b=i+1;break
s=s[:a]+'static int64_t sh_unused(uint64_t o,void*p){(void)o;(void)p;return -1;}\n'+s[b:]
import re
s=re.sub(r'__asm__ volatile\("mrs %0, (?:cntvct_el0|cntpct_el0|cntfrq_el0)" : "=r"\((\w+)\)\);',r'\1=1000000;',s)
(out/'gnm-host.inc').write_text(s)
for san in ([False] if arm else [False,True]):
 label='san' if san else 'host';extra=['-fsanitize=address,undefined'] if san else []
 run(['gcc',*flags,*extra,'-DLIFT_PM4_TEST','-I'+str(out),'-I'+str(p/'runtime/bare/gnm'),p/'tests/e1_b4/gnm.c',src/'lift_pm4_queue.c',src/'lift_sync.c','-o',out/(label+'-gnm')],label+'-gnm-build');run([out/(label+'-gnm')],label+'-gnm')

# Existing queue-allocation rollback test, now native host rather than QEMU.
(out/'gnm-host.c').write_text('#include "gnm-host.inc"\n')
run(['gcc',*flags,'-DLIFT_PM4_TEST','-I'+str(out),'-I'+str(p/'runtime/bare/gnm'),p/'runtime/switch/test/test_pm4_submit_oom.c',out/'gnm-host.c',src/'lift_pm4_queue.c',src/'lift_sync.c','-Wl,--wrap=calloc,--wrap=free','-o',out/'pm4-oom'],'pm4-oom-build');run([out/'pm4-oom'],'pm4-oom')

# Sensitivity controls: retaining GNM across either external transition MUST abort.
for label,old,new in [
 ('retained-pump','gnm_leave(); lift_sync_assert_unlocked(); lift_pm4_batch_commit_next(&batch); gnm_enter();','lift_pm4_batch_commit_next(&batch);'),
 ('retained-eq','gnm_leave();lift_sync_assert_unlocked();\n        me1_equeue_signal_flip','lift_sync_assert_unlocked();\n        me1_equeue_signal_flip')]:
 text=(out/'gnm-host.inc').read_text();assert old in text;text=text.replace(old,new);header=out/(label+'.inc');header.write_text(text)
 run(['gcc',*flags,'-DLIFT_PM4_TEST','-DGNM_HEADER="'+str(header)+'"','-I'+str(out),'-I'+str(p/'runtime/bare/gnm'),p/'tests/e1_b4/gnm.c',src/'lift_pm4_queue.c',src/'lift_sync.c','-o',out/label],label+'-build');run([out/label],label+'-negative',True)
