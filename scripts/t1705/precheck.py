from pathlib import Path
import hashlib,json,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/128d-crash-ab-upload';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[];checks=[]
for variant in ['A','B']:
 D=R/'out/128d-crash-ab-prepared'/variant;v=json.loads((D/'verification.json').read_text());isa=json.loads((D/'isa-final.json').read_text());review=(D/'review-final.txt').read_text(errors='replace')
 assert isa['status']=='PASS_ISA_ONLY'
 for name,a in v['artifacts'].items():
  p=R/a['path'];actual=sha(p);assert actual==a['sha256'] and p.stat().st_size==a['bytes'],str(p)
  assert actual==isa['hashes_final'][name]
 for name in ['nro','elf_final']:assert v['artifacts'][name]['sha256'] in review
 a=v['artifacts']['nro'];files.append(dict(local=str((R/a['path']).resolve()),remote='/switch/'+Path(a['path']).name,sha256=a['sha256'],bytes=a['bytes']))
 checks.append(dict(variant=variant,artifacts=v['artifacts'],verification_sha256=sha(D/'verification.json'),review_sha256=sha(D/'review-final.txt'),isa_sha256=sha(D/'isa-final.json'),review='APPROVED_DIAGNOSTIC_SCOPE',isa='PASS_ISA_ONLY',global_provenance='NOT_ACCREDITED',inherited='PARTIAL_DIAGNOSTIC authorized by T1705'))
(O/'upload-manifest.json').write_text(json.dumps(dict(files=files),indent=2)+'\n')
(O/'identity-precheck.json').write_text(json.dumps(dict(task='T1705 (subida A/B)',status='PASS_IDENTITIES',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidates=checks,physical_validation=False),indent=2)+'\n')
print('PASS: both candidates, all five artifacts, review and ISA identities match')
