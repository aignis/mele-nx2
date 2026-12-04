"""Run the preserved T3074 launcher with a single raw-register/stack capture."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

R = Path('V:/masseffect/me1-sw2')
task = sys.argv[1] if len(sys.argv)>1 else 't3092/pilot'
batch = len(sys.argv)>2 and sys.argv[2] in ['batch','pair8']
pair8 = len(sys.argv)>2 and sys.argv[2]=='pair8'
O = R/'out'/task
S = R/'out/t3074'
O.mkdir(parents=True, exist_ok=True)
assert not (O/'monitor.started').exists(), 'Do not repeat or overwrite this attempt'
for name in ['thor-manifest.json', 'save-inventory.json', 'heap-test.json', 'task-test.json', 'symbols.json']:
    shutil.copyfile(S/name, O/name)
sources = {}
for name in ['launch.py', 'run.py', 'measure.py', 'collect.py']:
    raw = (S/name).read_bytes()
    sources[name] = hashlib.sha256(raw).hexdigest()
    text = raw.decode().replace("'t3074'", repr(task)).replace("'out/t3074'", repr('out/'+task))
    if batch and name=='launch.py':
        text=text.replace('min(900,remaining()-20)','min(1800,remaining()-20)').replace('time.time()+1020','time.time()+1920')
    (O/name).write_text(text)
(O/'recipe.json').write_text(json.dumps(dict(source_hashes=sources,
    task=task,batch=batch,
    transformation="Replace output task literal with task argument; batch launcher watchdog cap 1800s, deadline1920s; custom capture.py retained beside this receipt",
    elf_sha256='7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c'), indent=2))
(O/'capture.py').write_text('''from pathlib import Path
import subprocess,json,time,sys
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3092/pilot'
sys.argv=['capture','t3092/pilot']
exec(compile((O/'measure.py').read_text().split("if __name__=='__main__':")[0],str(O/'measure.py'),'exec'))
a=snapshot('stabilization-start');time.sleep(30);b=snapshot('stabilization-end')
assert a['witness']['transform_hex']==b['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
tid=pid
(O/'maps-before.txt').write_text(shell('cat /proc/'+str(pid)+'/maps'))
begin=snapshot('regs-stack-start')
cmd=['shell',f'simpleperf record -e cpu-clock:u -f 99 -t {tid} --duration 60 --call-graph dwarf,1024 --no-unwind -o {remote}/raw.perf']
p=subprocess.run([adb,'-s','ff1a3e43',*cmd],capture_output=True,text=True,timeout=90)
(O/'record.stdout').write_text(p.stdout);(O/'record.stderr').write_text(p.stderr)
assert p.returncode==0,(p.returncode,p.stderr)
end=snapshot('regs-stack-end')
assert begin['witness']['transform_hex']==end['witness']['transform_hex']
assert end['counters']['vo_flips']>begin['counters']['vo_flips']
call(['pull',remote+'/raw.perf',str(O/'raw.perf')])
with (O/'raw.dump').open('w') as f:
 p=subprocess.run([adb,'-s','ff1a3e43','shell','simpleperf dump -i '+remote+'/raw.perf'],stdout=f,stderr=subprocess.PIPE,text=True,timeout=90)
(O/'dump.stderr').write_text(p.stderr)
assert p.returncode==0,(p.returncode,p.stderr)
(O/'capture.json').write_text(json.dumps(dict(command=cmd,tid=tid,begin=begin,end=end),indent=2))
print('RAW_CAPTURE_COMPLETE',flush=True)
''')
if batch:
    (O/'capture.py').write_text("TASK="+repr(task)+"\nPAIR8_ONLY="+repr(pair8)+"\n"+(Path(__file__).parent/'capture_batch.py').read_text())
env = dict(os.environ, T1966_DEADLINE_EPOCH=str(int(time.time()+2200)))
with (O/'pilot.stdout').open('w') as out, (O/'pilot.stderr').open('w') as err:
    p = subprocess.run([sys.executable, str(O/'run.py')], env=env, stdout=out, stderr=err)
print('PILOT_EXIT', p.returncode, flush=True)
sys.exit(p.returncode)
