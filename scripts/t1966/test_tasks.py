import os
from pathlib import Path
import subprocess,json,sys
W=Path('/mnt/v/masseffect/wt-e1-native-compose');R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');T=Path('/tmp/me1-build/t1966');D=W/'scripts/t1966';C=sys.argv[1]
assert (D/'task_test.c').read_bytes()==subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1966/task_test.c'])
wraps=['lift_heap_free','lift_heap_malloc','lift_heap_calloc','lift_heap_memalign','lift_heap_realloc','lift_heap_dispatch','lift_fast_heap_malloc','lift_fast_heap_calloc','lift_fast_heap_realloc']
cmd=['aarch64-linux-gnu-gcc','-static','-pthread','-O1','-g','-ffixed-x26','-ffixed-x28',str(D/'task_test.c'),str(O/'heap_probe.o'),str(O/'lift_heap.o'),str(O/'task_probe.o'),str(R/'out/t1931-thor133/objects/lift_heap_core.o'),'-o',str(T/'task_test')]+['-Wl,--wrap='+x for x in wraps];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(T/'task_test')],capture_output=True,text=True,timeout=30);(O/'task-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
rows=[dict(t.split('=',1) for t in s.split()[1:]) for s in p.stdout.splitlines() if s.startswith('T1964_PROGRESS ')];by={x['phase']:x for x in rows}
assert by['test_queued']['waiting']=='1' and by['test_queued']['waiting_bytes']=='8192'
assert by['test_running']['running']=='1' and by['test_running']['decomp_in']=='1' and by['test_running']['decomp_out']=='0'
assert by['test_consumed_not_freed']['done_live']=='1' and by['test_consumed_not_freed']['done_bytes']=='8192' and by['test_consumed_not_freed']['freed']=='0'
assert by['test_freed']['done_live']=='0' and by['test_freed']['freed']=='1'
for x in rows:
 for k in ['missing','overflow','bad_order','read_fail']:assert x[k]=='0',x
m=json.loads((O/'manifest.json').read_text());(O/'task-test.json').write_text(json.dumps(dict(status='PASS_QEMU_TASK_LIFECYCLE',commit=C,binary_sha256=m['binary']['sha256'],command=cmd,rows=rows,coverage=['exact task fields','queued vs running vs consumed but not freed','real heap free correlation','all registers/SP/NZCV unchanged by observation']),indent=2)+'\n');print('PASS_QEMU_TASK_LIFECYCLE')
