import importlib.util,json,subprocess,hashlib
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3261');O.mkdir(exist_ok=True)
B=Path('/tmp/me1-build/t3261');B.mkdir(parents=True,exist_ok=True);S=W/'runtime/switch/source'
sources=[W/'scripts/t3261/fixture.c']+[S/n for n in ['lift_session.c','lift_capture_exit.c','lift_autobench.c','lift_off_bench.c']]
cmd=['cc','-std=gnu11','-ffunction-sections','-fdata-sections','-I'+str(S),'-I'+str(W/'runtime/switch/profiler'),*[str(p) for p in sources],'-Wl,--gc-sections','-Wl,--wrap=fopen','-o',str(B/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('reader',W/'scripts/t2677/extract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);results=[]
import time
for case in ['normal','fail','diag','stale']:
 d=O/(case+'-'+str(time.time_ns()));d.mkdir();p=subprocess.run([str(B/'bank'),case],cwd=d,capture_output=True,text=True);(d/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
 if case=='diag':assert 'PASS_DIAG_EXCLUDED' in p.stdout;results.append(dict(case=case,status='PASS'));continue
 run=Path(next(l[4:] for l in p.stdout.splitlines() if l.startswith('DIR=')));run=d/run
 r=m.analyze(dict(run_dir=str(run),diagnostic='off'));assert r['eligible'],r['reasons'];assert all(w['seconds']==20 and w['frames']==200 for w in r['windows'])
 assert 'RUN_END' in (run/'session.partial').read_text();assert 'RUN_END' in (run/'t8-telemetry.log').read_text();assert 'LAUNCHER_CALLBACK' in p.stdout
 assert ('FINAL_HUD OFF: ERROR E/S' in p.stdout)==(case=='fail')
 if case=='stale':assert 'old_ack_rejected=1' in p.stdout and 'REDRAW_ERROR' in p.stdout
 (d/'reader.json').write_text(json.dumps(r,indent=2));results.append(dict(case=case,status='PASS',run=str(run),reader_eligible=r['eligible']))
(O/'result.json').write_text(json.dumps(dict(results=results,sources={str(p.relative_to(W)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},limits=['Native bank, actual session reserve/mark hook/SAMPLER serialization/IO closure/exit gates; synthetic profile and time, HUD acknowledgement and launcher callback.','E3 overlay/image verification pending; no NRO or physical run.']),indent=2))
print('PASS real session, mark hook, sampler, OFF reader, RUN_END, IO-fault visible text, exit gating, diag exclusion')


