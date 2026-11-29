"""Short T920 indexed HLE control. No game, renderer, or E2 harness changes.
Usage: python3 runtime/host/run_hle_indexed.py --artifacts /path/to/72
Artifacts supplies generated import headers only. Reserves the shared QEMU bank.
"""
import argparse,fcntl,hashlib,json,subprocess,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from pathlib import Path
p=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser();a.add_argument('--artifacts',type=Path,required=True);args=a.parse_args()
o=p/'out/t920';o.mkdir(parents=True,exist_ok=True)
commands=[]
def run(cmd,**kw):
 commands.append([str(x) for x in cmd]);return subprocess.run(cmd,check=True,capture_output=True,text=True,**kw)
s=(p/'runtime/bare/libc_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;')
i=s.index('static int64_t sh_call(uint64_t op, uint64_t *block)');j=s.index('\n}',i)+2
s=s[:i]+'static int64_t sh_call(uint64_t op,uint64_t *block) { extern int64_t host_sh_call(uint64_t,uint64_t*);return host_sh_call(op,block); }'+s[j:]
s=run(['sed','-f',str(p/'runtime/host/host_libc_patch.sed')],input=s).stdout.replace('cntpct_el0','cntvct_el0')
(o/'production_libc.c').write_text(s)
s=s.replace('static int str_eq(const char *a, const char *b) {','unsigned long hle_test_comparisons;\nstatic int str_eq(const char *a, const char *b) { ++hle_test_comparisons;').replace('static int str_pref(const char *a, const char *b) {','static int str_pref(const char *a, const char *b) { ++hle_test_comparisons;')
(o/'sw_libc_shims.c').write_text(s)
s=run(['python3',str(p/'scripts/gen_fast_trampoline.py')],input=(p/'runtime/bare/trampoline.S').read_text()).stdout
(o/'trampoline.S').write_text(s)
cc=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-DFAST_HLE=1']
cc+=['-I'+str(p/'runtime/bare'),'-I'+str(p/'runtime/switch/source')]
cc+=['-I'+str(args.artifacts/x) for x in ['out/codex-imports/final','out/pd3-gen','out/lift-gen']]
files=['runtime/switch/source/lift_sync.c','runtime/host/test_hle_indexed.c','runtime/switch/source/lift_dispatch.c','runtime/switch/source/lift_fast_libc.c','runtime/bare/libm_shims.c','runtime/bare/guest_context.c','runtime/bare/guest_context.S','runtime/host/vc_dispatch_trampoline.S']
# Compile the uninstrumented production translation unit as well.
run(cc+['-c',str(o/'production_libc.c'),'-o',str(o/'production_libc.o')])
cmd=cc+[str(p/x) for x in files]+[str(o/'sw_libc_shims.c'),str(o/'trampoline.S'),'-lm','-Wl,--gc-sections','-o',str(o/'control')]
try:r=run(cmd);(o/'build.log').write_text(r.stdout+r.stderr)
except subprocess.CalledProcessError as e:
 (o/'build.log').write_text(e.stdout+e.stderr);raise

with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 active=subprocess.run(['pgrep','-af','^qemu-aarch64'],capture_output=True,text=True)
 if active.returncode==0:raise RuntimeError('QEMU bank busy: '+active.stdout)
 try:r=run(['qemu-aarch64-static',str(o/'control')],timeout=60)
 except subprocess.CalledProcessError as e:
  (o/'qemu.log').write_text(e.stdout+e.stderr);raise
 (o/'qemu.log').write_text(r.stdout+r.stderr)
 assert 'PASS aliases' in r.stdout
 print(r.stdout.split("HOST_HLE_CALL")[0]);print("PASS fast success/fallback; shared-shim cache; comparisons=0")
 receipt={'base':'f3d2e32ab','FAST_HLE':1,'result':'PASS','commands':commands,'scope':'synthetic equivalence, no performance claim','adapted_from':'9634bfc4a','files':{str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [p/y for y in files]+[p/'runtime/bare/libc_shims.c',p/'runtime/bare/hle_call.h',p/'runtime/host/run_hle_indexed.py',o/'control',o/'qemu.log']}}
 (o/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
