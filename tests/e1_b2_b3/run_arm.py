
from pathlib import Path
import subprocess,json,sys
p=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
s=(p/'runtime/bare/dispatch_guest.S').read_text();s=s[s.index('#ifdef LIFT_INDIRECT_CACHE'):s.index('    .macro SAVE')]
s+='''
.global b2_test_publish
b2_test_publish:
 sub sp,sp,#32
 str x0,[sp,#16]
 mov x16,x1
 CACHE_STORE
 add sp,sp,#32
 ret
.global b2_test_read
b2_test_read:
 CACHE_FAST 0
 mov x0,#0
 ret
.global target_a
 target_a: mov x0,#0x1111
 ret
.global target_b
 target_b: mov x0,#0x2222
 ret
.section .note.GNU-stack,"",%progbits
'''
(out/'macros.S').write_text(s)
commands=[]
for label,cmd in [('compile',['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-DLIFT_INDIRECT_CACHE',str(out/'macros.S'),str(p/'tests/e1_b2_b3/arm_pairs.c'),'-o',str(out/'pairs-arm')]),('run',['timeout','60','qemu-aarch64-static',str(out/'pairs-arm')])]:
 if label=='run':
  # Do not enter an occupied QEMU resource; never disturb existing processes.
  busy=subprocess.run(['pgrep','-f','^qemu-aarch64'],capture_output=True,text=True)
  assert busy.returncode==1, 'QEMU busy; retry explicitly when free'
 r=subprocess.run(cmd,capture_output=True,text=True);(out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,r.stdout,flush=True);assert r.returncode==0,r.stderr
