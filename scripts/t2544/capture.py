"""Self PC sampling of the live main TID after typed Normandy restoration."""
from pathlib import Path
import sys,time,json,subprocess
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2544-thor-selfcpu');sys.argv=['capture','t2544-thor-selfcpu']
s=(O/'measure.py').read_text().split("if __name__=='__main__':")[0];exec(compile(s,str(O/'measure.py'),'exec'))
a=snapshot('stabilization-start');time.sleep(30);b=snapshot('stabilization-end');assert a['witness']['transform_hex']==b['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
tid=int(b['witness']['pid']);assert str(tid)==str(pid)
(O/'maps-before.txt').write_text(shell('cat /proc/'+str(pid)+'/maps'))
cmd=['shell','simpleperf record -e cpu-clock:u -f 99 -t '+str(tid)+' --duration 185 -o '+remote+'/selfcpu.perf']
t0=time.monotonic();p=subprocess.run([adb,'-s','ff1a3e43',*cmd],capture_output=True,text=True,timeout=210)
(O/'perf.stdout').write_text(p.stdout);(O/'perf.stderr').write_text(p.stderr)
(O/'capture.json').write_text(json.dumps(dict(command=cmd,tid=tid,pid=pid,event='cpu-clock:u',frequency=99,requested_seconds=185,elapsed_seconds=time.monotonic()-t0,returncode=p.returncode,identity='main native TID equals witnessed process PID; no guest PC reinterpretation',start=b),indent=2));assert p.returncode==0,p.stderr
c=snapshot('capture-end');assert b['witness']['transform_hex']==c['witness']['transform_hex']
call(['pull',remote+'/selfcpu.perf',str(O/'selfcpu.perf')])
for cmd,name in [('simpleperf report -i '+remote+'/selfcpu.perf --sort tid,dso,symbol --percent-limit 0 --raw-period -n --csv','self-report.csv'),('simpleperf report-sample -i '+remote+'/selfcpu.perf','pc-samples.txt')]:
 (O/name).write_text(shell(cmd))
print('CAPTURE_PASS',tid,flush=True)
