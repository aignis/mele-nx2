"""Frozen commit QEMU bridge test, exact ELF format inspection, host C syntax.
Run inside WSL: python3 scripts/t3088/bench.py COMMIT /mnt/v/.../out/t3088
"""
import sys,subprocess,json,tarfile,io,hashlib
from pathlib import Path
commit,out=sys.argv[1],Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
repo=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(repo/'.git')]
commit=subprocess.check_output(g+['rev-parse',commit],text=True).strip()
root=Path('/tmp/me1-build/t3088');root.mkdir(parents=True,exist_ok=True)
paths=['scripts/t3088','scripts/t3087','scripts/t2677','renderer/base133/layers/01/t3059_present.h','runtime/switch/source']
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',commit,*paths]))) as f:f.extractall(root,filter='data')
def run(cmd):
    r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;return r.stdout+r.stderr
receipt=json.loads((repo/'out/t3064/qemu/receipt.json').read_text())
cmd=receipt['compile'];cmd=[x.replace('/tmp/me1-build/t3064-qemu',str(root)).replace('scripts/t3059/fixture.cpp','scripts/t3088/fixture.cpp') for x in cmd]
log=run(cmd)
link=[x.replace('/tmp/me1-build/t3064-qemu',str(root)).replace('/mnt/v/masseffect/me1-sw2/out/t3064/qemu/fixture.elf',str(out/'fixture.elf')) for x in receipt['link']];log+=run(link)
qemu=receipt['command'][:5]+[str(out/'fixture.elf'),str(out/'bridge.jsonl')];log+=run(qemu)
log+=run(['python3',str(root/'scripts/t3088/test.py'),str(out)])
log+=run(['python3',str(root/'scripts/t3088/inspect.py'),str(repo/'out/t3064/switch.elf'),str(out)])
# Only capture hooks are stubbed; compile and execute the actual session writer.
(root/'capture.h').write_text('static inline void pf_switch_stop(void){}\nstatic inline void pf_switch_failure(void){}\n')
cc=['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-I'+str(root),'-I'+str(root/'runtime/switch/source'),str(root/'scripts/t3088/session.c'),str(root/'runtime/switch/source/lift_session.c'),'-o',str(root/'session')]
log+=run(cc)
log+=run([str(root/'session'),str(out/'session-main.log'),str(out/'session-extra.log')])
(out/'test.log').write_text(log)
tracked=subprocess.check_output(g+['ls-tree','-r','--name-only',commit,*paths],text=True).splitlines()
inputs={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in tracked}
assert all(h==hashlib.sha256(subprocess.check_output(g+['show',commit+':'+p])).hexdigest() for p,h in inputs.items())
(out/'receipt.json').write_text(json.dumps(dict(commit=commit,inputs=inputs,compile=cmd,link=link,qemu=qemu,session_compile=cc,binary_sha256=hashlib.sha256((out/'fixture.elf').read_bytes()).hexdigest(),scope='AArch64 Linux QEMU bridge header; not Horizon backend integration'),indent=2)+'\n')
print(log)
