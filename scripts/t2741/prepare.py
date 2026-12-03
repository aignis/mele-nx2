"""Local-only inventory/profile preparation from completed T2741 snapshot."""
import json,hashlib
from pathlib import Path
O=Path('V:/masseffect/me1-sw2/out/t2741');S=O/'snapshot'
r=json.loads((S/'receipt.json').read_text());assert r['complete'] and not r['remote_modified']
allowed={'/me1/overlay.cfg','/me1/autobench.cfg','/me1/calibration.enable','/switch/me1-drv0.cfg','/switch/me1-drv0-interactive.cfg','/switch/me1-gpu-timestamp.cfg'}
moves=[];restores=[]
for c in r['configs']:
 if c['exists']:
  p=Path(c['local']);assert p.stat().st_size==c['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==c['sha256']
 if c['remote'] not in allowed or not c['exists']:continue
 src=c['remote'];directory,name=src.rsplit('/',1);names={e['name'] for e in r['inventories'][directory]};n=0
 while True:
  suffix='.saved-T2741'+('-'+str(n) if n else '')
  if name+suffix not in names:break
  n+=1
 move=dict(source=src,destination=src+suffix,bytes=c['bytes'],sha256=c['sha256']);moves.append(move);restores.insert(0,dict(move,source=move['destination'],destination=src))
def save(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
save('profile-quarantine.json',dict(status='PREPARATION_ONLY_REVALIDATE_BEFORE_USE',moves=moves))
save('profile-restore.json',dict(status='PREPARATION_ONLY_NEVER_OVERWRITE_DESTINATIONS',moves=restores))
base=json.loads(Path('V:/masseffect/me1-sw2/out/t2739/session.json').read_text());base['snapshot']=dict(receipt=str(S/'receipt.json'),sha256=hashlib.sha256((S/'receipt.json').read_bytes()).hexdigest(),finished_utc=r['finished_utc'],requires_live_revalidation=True,configuration_states=r['configs']);base['configuration']['snapshot_status']='READ_ONLY_VERIFIED_AT_T2741_NOT_CURRENT_AT_MORNING';base['remote_modified']=False
save('session.json',base);save('sd-inventory.json',dict(source_receipt=str(S/'receipt.json'),inventories=r['inventories'],control=r['control'],archived=False))
save('receipt.json',dict(task='T2741',status='READ_ONLY_SNAPSHOT_VERIFIED',snapshot=base['snapshot'],completed_batch_connections=r['connections'],prior_local_error_receipt='out/t2741/receipt-incomplete.json',attempted_batches=2,remote_modified=False,nro_downloaded=False,control=r['control'],profile_states=[dict(remote=c['remote'],exists=c['exists'],sha256=c.get('sha256'),bytes=c.get('bytes')) for c in r['configs']],quarantine_count=len(moves),restore='Profile moves are LOCAL manifests only; revalidate all source content AND free destinations before any morning mutation; new overlay/flags must be quarantined before restore; preserve initial absences.'))
print('VERIFIED',[(c['remote'],c['exists'],c.get('bytes')) for c in r['configs']])
