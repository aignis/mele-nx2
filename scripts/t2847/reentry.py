"""Exercise recursive indirect callbacks while colliding cache rows are replaced."""
from pathlib import Path
import subprocess,sys,json,fcntl,re
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2847');B=Path('/home/icasula/me1-build/t2847/reentry');B.mkdir(parents=True,exist_ok=True)
(B/'symbols.s').write_text('.globl _fn_0x100\n.globl _fn_0x1000100\n');subprocess.run([sys.executable,W/'tools/gen_dispatch_table.py',B,B],check=True)
s=(W/'scripts/t2847/routes.c').read_text().replace('__thread unsigned lift_quota_left=100;','__thread unsigned lift_quota_left=100,lift_preemptive_mode;').replace('unsigned lift_fast_diag_block,recomp_sample_enabled;','unsigned lift_fast_diag_block;')
s=re.sub(r'void \*recomp_lookup_guest\(uint64_t rip\)\{.*?\n\}','void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}',s,flags=re.S)
s += '\nuint64_t recursive_callback(void){assert(probe_call(0x100)==111);assert(probe_jump(0x100)==111);return 222;}\n'
(B/'reentry.c').write_text(s)
s=(W/'scripts/t2847/routes.S').read_text().replace('target_b:\n mov x19,#222\n ret','target_b:\n stp x19,x30,[sp,#-16]!\n bl recursive_callback\n ldr x30,[sp,#8]\n add sp,sp,#16\n mov x19,x0\n ret')
s+='\n.global _fn_0x100,_fn_0x1000100\n_fn_0x100: b target_a\n_fn_0x1000100: b target_b\n';(B/'reentry.S').write_text(s);results=[]
for mode in ['off','on']:
 exe=B/mode;cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-no-pie','-Wl,-Ttext-segment=0x50000000','-DLIFT_INDIRECT_CACHE',*(['-DLIFT_INDIRECT_ROW_CACHE'] if mode=='on' else []),'-I'+str(W/'runtime/bare'),B/'reentry.c',B/'reentry.S',B/'dispatch_gen.c',W/'runtime/bare/dispatch_guest.S',W/'runtime/bare/guest_context.S','-o',exe]
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/('reentry-'+mode+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);p=subprocess.run(['qemu-aarch64-static','-cpu','max',exe],capture_output=True,text=True,timeout=90)
 (O/('reentry-'+mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;results.append(dict(mode=mode,result=p.stdout.strip()));print('REENTRY_PASS',mode,flush=True)
(O/'reentry.json').write_text(json.dumps(dict(status='PASS',results=results,scope='Four concurrent threads; each target_b recursively CALLs and JMPs target_a, replacing its colliding row; context/LR nesting and outer return value verified'),indent=2))
