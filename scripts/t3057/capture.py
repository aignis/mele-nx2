"""Existing simpleperf sampler, one exact main TID and three stable windows."""
from pathlib import Path
import sys,time,json,subprocess
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3057';sys.argv=['capture','t3057']
s=(O/'measure.py').read_text().split("if __name__=='__main__':")[0];exec(compile(s,str(O/'measure.py'),'exec'))
a=snapshot('stabilization-start');time.sleep(30);b=snapshot('stabilization-end')
expected='0058a2c56b002746d8ed0cc7000000000040000000000000'
assert a['witness']['transform_hex']==b['witness']['transform_hex']==expected
tid=int(b['witness']['pid']);assert tid==pid
(O/'maps-before.txt').write_text(shell('cat /proc/'+str(pid)+'/maps'))
windows=[]
for i in range(1,4):
 begin=snapshot(f'window-{i}-start')
 cmd=['shell',f'simpleperf record -e cpu-clock:u -f 99 -t {tid} --duration 60 -o {remote}/window-{i}.perf']
 t0=time.monotonic();p=subprocess.run([adb,'-s','ff1a3e43',*cmd],capture_output=True,text=True,timeout=90)
 (O/f'window-{i}.stdout').write_text(p.stdout);(O/f'window-{i}.stderr').write_text(p.stderr)
 assert p.returncode==0,p.stderr
 end=snapshot(f'window-{i}-end')
 assert begin['witness']['logical_map']==end['witness']['logical_map']=='MapNOR01'
 assert begin['witness']['transform_hex']==end['witness']['transform_hex']==expected
 assert end['counters']['vo_flips']>begin['counters']['vo_flips']
 call(['pull',f'{remote}/window-{i}.perf',str(O/f'window-{i}.perf')])
 (O/f'window-{i}.csv').write_text(shell(f'simpleperf report -i {remote}/window-{i}.perf --sort tid,dso,symbol --percent-limit 0 --raw-period -n --csv'))
 (O/f'window-{i}.samples').write_text(shell(f'simpleperf report-sample -i {remote}/window-{i}.perf'))
 windows.append(dict(window=i,tid=tid,pid=pid,command=cmd,elapsed=time.monotonic()-t0,begin=begin,end=end))
 (O/'capture.json').write_text(json.dumps(dict(windows=windows),indent=2))
 print('WINDOW_PASS',i,tid,flush=True)
