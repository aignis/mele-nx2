import subprocess,json,hashlib
from pathlib import Path
b=Path(__file__).resolve().parent;o=Path('/mnt/v/masseffect/me1-sw2/out/t3166');o.mkdir(exist_ok=True);rows=[]
for enabled in [False,True]:
 exe=o/('enabled' if enabled else 'disabled');cmd=['cc','-std=c11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',*(['-DLIFT_BENCH_TEST_ENABLE'] if enabled else []),str(b/'fixture.c'),str(b/'lift_autobench.c'),'-o',str(exe)]
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
 r=subprocess.run([str(exe)],capture_output=True,text=True);(o/(exe.name+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr;rows.append({'bank_enable':enabled,'stdout':r.stdout,'command':cmd})
(o/'receipt.json').write_text(json.dumps({'status':'PASS','rows':rows,'sources':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in b.glob('*') if p.is_file()},'limits':['Synthetic T2712-derived core bank; no physical signal validation','Production sources and automatic activation unchanged; default isolated core OFF','E2 must carry isolated delta and provide separate hint/complete signals after validation']},indent=2));print('T3166_PASS',rows)
