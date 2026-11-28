"""Short T917 runtime control. No game, renderer, or E2 harness changes.
Usage: python3 runtime/host/run_hle_counts.py --artifacts /path/to/72
Artifacts supplies generated import headers only. Reserves the shared QEMU bank.
"""
import argparse,fcntl,hashlib,json,subprocess,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from pathlib import Path
p=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser();a.add_argument('--artifacts',type=Path,required=True);args=a.parse_args()
o=p/'out/t917';o.mkdir(parents=True,exist_ok=True)
commands=[]
def run(cmd,**kw):
 commands.append([str(x) for x in cmd]);return subprocess.run(cmd,check=True,capture_output=True,text=True,**kw)
s=(p/'runtime/bare/libc_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;')
i=s.index('static int64_t sh_call(uint64_t op, uint64_t *block)');j=s.index('\n}',i)+2
s=s[:i]+'static int64_t sh_call(uint64_t op,uint64_t *block) { extern int64_t host_sh_call(uint64_t,uint64_t*);return host_sh_call(op,block); }'+s[j:]
s=run(['sed','-f',str(p/'runtime/host/host_libc_patch.sed')],input=s).stdout.replace('cntpct_el0','cntvct_el0')
(o/'sw_libc_shims.c').write_text(s)
s=run(['python3',str(p/'scripts/gen_fast_trampoline.py')],input=(p/'runtime/bare/trampoline.S').read_text()).stdout
(o/'trampoline.S').write_text(s)
cc=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-DLIFT_HLE_COUNTS']
cc+=['-I'+str(p/'runtime/bare'),'-I'+str(p/'runtime/switch/source')]
cc+=['-I'+str(args.artifacts/x) for x in ['out/codex-imports/final','out/pd3-gen','out/lift-gen']]
files=['runtime/host/test_hle_counts.c','runtime/switch/source/lift_dispatch.c','runtime/switch/source/lift_fast_libc.c','runtime/bare/libm_shims.c','runtime/bare/guest_context.c','runtime/bare/guest_context.S','runtime/host/vc_dispatch_trampoline.S']
cmd=cc+[str(p/x) for x in files]+[str(o/'sw_libc_shims.c'),str(o/'trampoline.S'),'-lm','-Wl,--gc-sections','-o',str(o/'control')]
try:r=run(cmd);(o/'build.log').write_text(r.stdout+r.stderr)
except subprocess.CalledProcessError as e:
 (o/'build.log').write_text(e.stdout+e.stderr);raise
# Verify default compilation emits no diagnostic dependency.
for source in ['runtime/switch/source/lift_dispatch.c',str(o/'sw_libc_shims.c')]:
 src=Path(source);src=src if src.is_absolute() else p/src
 dest=o/(src.stem+'-off.o')
 run([x for x in cc if x!='-DLIFT_HLE_COUNTS']+['-c',str(src),'-o',str(dest)])
 assert 'lift_hle_counts_' not in run(['aarch64-linux-gnu-nm','-u',str(dest)]).stdout
lock=open('/home/icasula/qemu-bank.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
# A process may predate the locking convention; never overlap it.
if subprocess.run(['pgrep','-f','^qemu-aarch64'],capture_output=True).returncode==0:raise SystemExit('QEMU_BUSY')
logs=[]
for mode in [[],['on']]:

 try:r=run(['timeout','5s','qemu-aarch64-static',str(o/'control')]+mode)
 except subprocess.CalledProcessError as e:
  (o/'failure.log').write_text(e.stdout+e.stderr);raise
 name='on' if mode else 'off';(o/(name+'.log')).write_text(r.stdout+r.stderr);logs.append(r.stdout)
assert 'RETURNS 7 8 8192 bytes=AAA' in logs[0] and 'RETURNS 7 8 8192 bytes=AAA' in logs[1]
receipt={'result':'PASS','base':'66bf46f4','commands':commands,'scope':'short synthetic control; no game overhead claim','logs':logs,'files':{str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [p/y for y in files]+list((p/'runtime/switch/source').glob('lift_hle_counts*.h'))+[p/'runtime/host/Makefile',p/'runtime/bare/libc_shims.c',p/'runtime/bare/hle_counts.h',p/'scripts/gen_fast_trampoline.py',p/'runtime/host/run_hle_counts.py',o/'control',o/'off.log',o/'on.log']}}
(o/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(logs[0]+logs[1]);print(o/'receipt.json')
