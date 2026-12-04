import json,subprocess,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');E=Path('/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869');W=Path(__file__).resolve().parents[2];O=R/'out/t3204';O.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
changed=set((O/'active-E3-paths.txt').read_text().splitlines());contract=json.loads((R/'out/t3177/handoff.json').read_text())['contract']['headers'];pre=json.loads((R/'out/t3203/prelink.json').read_text());units=[]
for row in pre['snapshots']:
 if row['status']!='HEADER_INCOMPATIBLE':continue
 obj=row['selected'];rec=json.loads(Path(obj['receipt']).read_text());rows=rec['sources']+rec['headers'];block=[];overrides=[]
 for h in rows:
  gp=h.get('git_path')
  if gp in contract:
   data=subprocess.check_output(G+['show','d51d6c1:'+gp]);assert hashlib.sha256(data).hexdigest()==contract[gp];overrides.append(gp)
  elif gp in changed:
   actual=(E/gp).read_bytes().replace(b'\r\n',b'\n');expected=subprocess.check_output(G+['show',h['commit']+':'+gp]).replace(b'\r\n',b'\n')
   if actual!=expected:block.append(dict(path=gp,working_sha256=hashlib.sha256(actual).hexdigest(),receipt_sha256=h['git_blob_sha256'],reason='E3 active uncommitted dependency; final committed blob missing'))
 units.append(dict(member=row['member'],original=obj,source_commit=rec['sources'][0]['commit'],recipe=rec['command'],snapshots_override=overrides,missing=block,status='WAIT_E3_COMMITTED_DEPENDENCY' if block else 'READY_CANONICAL_SNAPSHOTS',receipt=rec))
(O/'plan.json').write_text(json.dumps(dict(task='T3204',units=units),indent=2)+'\n');print([(u['member'],u['status'],[b['path'] for b in u['missing']]) for u in units])

