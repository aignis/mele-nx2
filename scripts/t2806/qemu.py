from pathlib import Path
import subprocess,json,sys,fcntl
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2806');T=Path('/tmp/me1-build/t2806');T.mkdir(exist_ok=True,parents=True)
mode=sys.argv[1];diag='--diag' in sys.argv;extra='--extra' in sys.argv;generated='--generated' in sys.argv;tag=mode+('-diag' if diag else '')+('-extra' if extra else '')+('-generated' if generated else '');assert mode in ['baseline','candidate'];here=W/'scripts/t2806'
src=W/'runtime/switch/source/sw_trampoline.S' if mode=='candidate' else O/'baseline-sw_trampoline.S'
if generated:src=O/'generated-trampoline.S'
if '--object' in sys.argv:
 src=O/(mode+'-native.o');tag+='-object'
if '--switch-object' in sys.argv:
 src=O/(mode+'-switch.o');tag+='-switch-object'
if mode=='baseline' and '--object' not in sys.argv and '--switch-object' not in sys.argv:src.write_bytes(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','be534629:runtime/switch/source/sw_trampoline.S']))
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-I'+str(W/'runtime/bare'),str(here/'bank.c'),str(here/'registers.S'),str(src),str(W/'runtime/bare/guest_context.S'),'-o',str(T/tag)]+(['-DLIFT_CALL_DIAGNOSTICS'] if diag else [])
p=subprocess.run(cmd,capture_output=True,text=True);(O/(tag+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);p=subprocess.run(['qemu-aarch64-static',str(T/tag)]+(['--extra'] if extra else [])+(['-DLIFT_CALL_DIAGNOSTICS'] if diag else []),capture_output=True,text=True,timeout=60)
(O/(tag+'-qemu.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
print(p.stdout)
