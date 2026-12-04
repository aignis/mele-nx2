import json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3216';p=json.loads((O/'plan.json').read_text());m=json.loads((R/'out/t3179/objects.json').read_text());row=next(r for r in m['objects']if r['member']=='lift_capture_exit.o');rec=json.loads(Path(row['receipt']).read_text());p['units'].append(dict(member='lift_capture_exit.o',receipt=rec,mapping=[dict(git_path=r['git_path'])for r in rec['sources']+rec['headers'] if r.get('origin')=='git']));(O/'plan.json').write_text(json.dumps(p,indent=2))
