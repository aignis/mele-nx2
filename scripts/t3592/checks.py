"""Directed host checks of real identity/error code; no graphics."""
import subprocess,pathlib,json
W=pathlib.Path(__file__).resolve().parents[2];O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t3592/checks');O.mkdir(parents=True,exist_ok=True)
B=pathlib.Path('/tmp/me1-build/t3592/checks');B.mkdir(parents=True,exist_ok=True)
results=[]
for name in ['identity','errors']:
 cmd=['gcc','-D_GNU_SOURCE','-std=c11','-O1','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(W/'runtime/switch/source'),'-I'+str(W/'runtime/switch/profiler'),str(W/'scripts/t3592'/ (name+'.c')),'-o',str(B/name)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 p=subprocess.run([str(B/name)],cwd=B,capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 results.append(dict(case=name,status='PASS',output=p.stdout.strip()));print(p.stdout.strip())
(O/'tests.json').write_text(json.dumps(results,indent=2))
