"""18 comparable windows: control + eight AB/BA pairs + control.

TASK is injected by pilot.py. External sampling only; internal sampler remains
disabled. Endpoints retain typed geometry and main-TID schedstat for CPU/flip.
"""
from pathlib import Path
import json
import subprocess
import sys
import time

R=Path('V:/masseffect/me1-sw2');O=R/'out'/TASK
sys.argv=['capture',TASK]
exec(compile((O/'measure.py').read_text().split("if __name__=='__main__':")[0],str(O/'measure.py'),'exec'))
a=snapshot('stabilization-start');time.sleep(30);b=snapshot('stabilization-end')
expected='0058a2c56b002746d8ed0cc7000000000040000000000000'
assert a['witness']['transform_hex']==b['witness']['transform_hex']==expected
(O/'maps-before.txt').write_text(shell('cat /proc/'+str(pid)+'/maps'))
clock_cmd='for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq || echo UNAVAILABLE:$?; done; for p in /sys/class/thermal/thermal_zone[0-9]; do echo THERMAL:$p; cat $p/temp 2>&1 || echo UNAVAILABLE:$?; done'
plan=[(0,'none')]
for pair in range(1,9):plan.extend((pair,mode) for mode in (['pc','raw'] if pair%2 else ['raw','pc']))
plan.append((9,'none'))
if globals().get('PAIR8_ONLY',False):plan=[(0,'none'),(8,'raw'),(8,'pc'),(9,'none')]
windows=json.loads((O/'capture.json').read_text())['windows'] if globals().get('RESUME',False) else []
assert [(w['pair'],w['mode']) for w in windows]==plan[:len(windows)]
for index,(pair,mode) in enumerate(plan):
    if index<len(windows):continue
    stem=f'{index:02d}-{pair}-{mode}'
    clocks_begin=shell(clock_cmd);begin=snapshot(stem+'-start')
    start=time.monotonic();cmd=None
    if mode=='none':time.sleep(60)
    else:
        suffix=' --call-graph dwarf,1024 --no-unwind' if mode=='raw' else ''
        cmd=f'simpleperf record -e cpu-clock:u -f 99 -t {pid} --duration 60{suffix} -o {remote}/{stem}.perf'
        p=subprocess.run([adb,'-s','ff1a3e43','shell',cmd],capture_output=True,text=True,timeout=90)
        (O/(stem+'.stdout')).write_text(p.stdout);(O/(stem+'.stderr')).write_text(p.stderr)
        assert p.returncode==0,(cmd,p.returncode,p.stderr)
    elapsed=time.monotonic()-start;end=snapshot(stem+'-end');clocks_end=shell(clock_cmd)
    assert begin['witness']['logical_map']==end['witness']['logical_map']=='MapNOR01'
    assert begin['witness']['transform_hex']==end['witness']['transform_hex']==expected
    assert end['counters']['vo_flips']>begin['counters']['vo_flips']
    row=dict(index=index,pair=pair,mode=mode,stem=stem,command=cmd,elapsed=elapsed,begin=begin,end=end,clocks_begin=clocks_begin,clocks_end=clocks_end)
    windows.append(row)
    (O/'capture.json').write_text(json.dumps(dict(plan=plan,windows=windows),indent=2))
    print('WINDOW_PASS',stem,flush=True)
    if cmd:
        call(['pull',remote+'/'+stem+'.perf',str(O/(stem+'.perf'))])
        if mode=='raw':
            with (O/(stem+'.dump')).open('w') as f:
                p=subprocess.run([adb,'-s','ff1a3e43','shell','simpleperf dump -i '+remote+'/'+stem+'.perf'],stdout=f,stderr=subprocess.PIPE,text=True,timeout=90)
            assert p.returncode==0,p.stderr
print('BATCH_COMPLETE',flush=True)
