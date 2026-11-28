"""Run the composed candidate banks once; keep individual logs and return codes."""
from pathlib import Path
import subprocess,json
r=Path(__file__).resolve().parents[2];o=r/'out/t72/tests';o.mkdir(parents=True,exist_ok=True)
commands=[['python3','tests/e2_session/test_session.py',str(o/'session')],['python3','tests/e2_session/test_audio_session.py',str(o/'audio-session')],['bash','tests/e2_audio/run.sh'],['bash','tests/e1_audio_diag/run.sh']]+[['python3','tests/'+t+'/run.py'] for t in ['t718','t703','t662','t681','t684','t731','t649','t626']]+[['python3','tests/t663/run.py',str(o/'channel')],['python3','tests/t65/run_host.py'],['python3','tests/t701/build_physical.py']]
results=[]
for i,cmd in enumerate(commands):
 with (o/(str(i)+'.log')).open('w') as log:p=subprocess.run(cmd,cwd=r,stdout=log,stderr=log)
 results.append(dict(command=cmd,rc=p.returncode))
(o/'results.json').write_text(json.dumps(results,indent=2))
assert all(x['rc']==0 for x in results),results
