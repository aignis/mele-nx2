from pathlib import Path
import subprocess,tempfile,json,re
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t290/sample';O.mkdir(exist_ok=True);S=R/'runtime/switch/source';D=R/'renderer/switch_videocore/diagnostics';U=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')
commands=[['gcc','-O2','-ffunction-sections','-c',str(S/'lift_session.c'),'-o',str(O/'session.o')],['g++','-std=c++20','-O2','-ffunction-sections','-fdata-sections','-I'+str(S),'-I'+str(D),'-I'+str(U/'vma/include'),'-I'+str(U/'vulkan-headers/include'),str(T/'sample.cpp'),str(D/'t196_buffer_diag.cpp'),str(O/'session.o'),'-Wl,--gc-sections','-pthread','-o',str(O/'sample')]]
for c in commands:
 p=subprocess.run(c,capture_output=True,text=True);assert p.returncode==0,p.stderr
root=Path(tempfile.mkdtemp(dir=O));p=subprocess.run([str(O/'sample'),str(root)],capture_output=True,text=True,timeout=15);assert p.returncode==0,p.stderr
text=next(root.rglob('t8-buffer.log')).read_text();(T/'evidence/sample.log').write_text(text)
rows=[dict(re.findall(r'(\w+)=(\S+)',s)) for s in text.splitlines() if 'event=memory_sample' in s];assert len(rows)==4
intervals=[int(b['tick_ms'])-int(a['tick_ms']) for a,b in zip(rows,rows[1:])];assert all(900<=v<=1300 for v in intervals),intervals
assert not any('event='+event in text for event in ['range','create','retire','destroy'])
(T/'evidence/sample.json').write_text(json.dumps(dict(status='PASS',samples=len(rows),intervals_ms=intervals,commands=commands,scope='Native Linux cadence using exact sample function and real flushed writer. Process svc values unavailable here; Horizon query deferred.',range_lifetime_writes=0),indent=2));print('PASS cadence',intervals)
