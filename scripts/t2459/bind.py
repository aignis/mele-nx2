"""Bind existing final CPU measurement to local delivery; never contacts devices."""
from pathlib import Path
import hashlib,json,csv
ROOT=Path('V:/masseffect/me1-sw2')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 result=Path('metadata/tasks/T2452/result.json');x=json.loads(result.read_text())
 assert x['status']=='PAIRED_THOR2_MEASURED'
 prep=json.loads((ROOT/'out/t2438-thor2/preparation.json').read_text())
 artifacts={}
 for side,key in [('control','control_sha256'),('candidate','candidate_sha256')]:
  p=Path(prep['identities'][side]['elf']);digest=sha(p)
  assert digest==x[key]==prep['identities'][side]['sha256']
  artifacts[side]=dict(path=str(p),bytes=p.stat().st_size,sha256=digest)
 for name in ['table.csv','threads.csv']:
  p=Path('metadata/tasks/T2452')/name
  assert sha(p)==x['evidence'][name]['sha256']
 rows=list(csv.DictReader(Path('metadata/tasks/T2452/table.csv').open()))
 control=next(r for r in rows if r['phase']=='F3-AF control');candidate=next(r for r in rows if r['phase']=='F4 final T2438')
 delta=100*(float(candidate['SubmitFlip/s mean'])/float(control['SubmitFlip/s mean'])-1)
 assert abs(delta-x['delta_submitflip_percent'])<1e-10
 p=Path('metadata/tasks/T2455/receipt.json');delivery=json.loads(p.read_text());nro=Path(delivery['canonical_nro'])
 assert sha(nro)==delivery['sha256'] and nro.stat().st_size==delivery['bytes']
 artifacts['nro']=dict(path=str(nro),bytes=nro.stat().st_size,sha256=delivery['sha256'])
 # Preserve both final Switch ELF and measured Thor ELF without copying/relinking.
 for name in ['switch.elf','switch-nx2.elf']:
  pelf=ROOT/'out/t2438-f4-switch'/name
  artifacts[name]=dict(path=str(pelf),bytes=pelf.stat().st_size,sha256=sha(pelf))
 binding=dict(task='T2459',source_commit='431320804d56e5a59d811cf4e03bc75244488a7d',receipt=str(result),receipt_sha256=sha(result),table='metadata/tasks/T2452/table.csv',control_submitflip_s=float(control['SubmitFlip/s mean']),candidate_submitflip_s=float(candidate['SubmitFlip/s mean']),delta_percent=delta,status='PASS_PAIRED_CPU_THOR_ONLY',artifacts=artifacts,limits=x['limits'])
 delivery['final_thor2']=binding
 delivery['status']='BLOCKED_PENDING_ACTIVE_STRESS_AND_ARM_AUDIO'
 delivery['blocking_gates']={'active_ARM_stress_with_witnesses':'PENDING','native_ARM_audio_bank_and_playback_loop_during_stress':'PENDING'}
 delivery['command_must_not_run']='Until active stress and ARM audio gates are evidenced and upload is authorized'
 delivery['updated_by']='T2459'
 for p in [Path('metadata/tasks/T2455/receipt.json'),ROOT/'out/t2455-local-delivery/delivery.json']:
  p.write_text(json.dumps(delivery,indent=2)+'\n')
 p=Path('metadata/tasks/T2459');p.mkdir(parents=True,exist_ok=True)
 (p/'receipt.json').write_text(json.dumps(binding,indent=2)+'\n')
 print('PASS existing NRO, Switch ELF, paired Thor ELF, CSV hashes; local package bound; FTP not invoked')
if __name__=='__main__':main()
