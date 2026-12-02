"""One T2160 execution, unchanged ELF/environment, stopped at allocator abort."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t2160-coherent-replay'
D = Path('/tmp/me1-build/t2164/debugger/root')
baseline = json.loads((O/'result.json').read_text())
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
elf = Path('/tmp/me1-build/t2160/replay')
assert sha(elf) == baseline['binary']['sha256'] == sha(O/'replay')
assert sha(baseline['capture']['path']) == baseline['capture']['sha256']
assert not (O/'t2164-result.json').exists(), 'Single execution guard'
gdb_script = '''set pagination off
set confirm off
set breakpoint pending on
set print elements 64
set disable-randomization off
set debuginfod enabled off
unset environment LD_LIBRARY_PATH
handle SIGABRT stop print nopass
python
import gdb
last_free = {}
class FreeArgument(gdb.Breakpoint):
    def stop(self):
        t = gdb.selected_thread().global_num
        last_free[t] = int(gdb.parse_and_eval('$rdi'))
        return False
FreeArgument('__libc_free', internal=True)
end
break malloc_printerr
run
python
t = gdb.selected_thread()
print('T2164_LAST_FREE_BY_THREAD', {k:hex(v) for k,v in last_free.items()})
print('T2164_STOP_THREAD', t.global_num if t else None)
if t: print('T2164_FREE_ARGUMENT', hex(last_free.get(t.global_num,0)))
end
info registers
bt full
thread apply all bt full
info sharedlibrary
info breakpoints
quit
'''
(O/'t2164.gdb').write_text(gdb_script)
env = dict(os.environ, **baseline['environment'])
env['LD_LIBRARY_PATH'] = str(D/'usr/lib/x86_64-linux-gnu')
command = ['timeout','900','xvfb-run','-a',str(D/'usr/bin/gdb'),'-nx','-batch',
           '-ex', 'set data-directory '+str(D/'usr/share/gdb'),
           '-x',str(O/'t2164.gdb'),'--args',str(elf),
           baseline['capture']['path'],'0x55c20000']
result = dict(task='T2164',baseline_commit='140ae6394863c9487ca2e29106cb4b498d9b2c03',
              binary_sha256=sha(elf),environment=baseline['environment'],command=command,
              execution_attempts=1,status='RUNNING',free_argument='last __libc_free entry RDI per GDB thread; abort thread selected')
(O/'t2164-result.json').write_text(json.dumps(result,indent=2))
start = time.monotonic()
with (O/'t2164-gdb.log').open('w') as log:
    p = subprocess.run(command,cwd=O,env=env,stdout=log,stderr=subprocess.STDOUT)
result.update(rc=p.returncode,seconds=time.monotonic()-start,binary_unchanged=sha(elf)==baseline['binary']['sha256'],status='CAPTURE_FINISHED')
result['log_sha256']=sha(O/'t2164-gdb.log')
(O/'t2164-result.json').write_text(json.dumps(result,indent=2))
with gzip.open(O/'t2164-gdb.log.gz','wb') as f:
    f.write((O/'t2164-gdb.log').read_bytes())
print(json.dumps(result,indent=2))
