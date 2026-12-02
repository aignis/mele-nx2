"""Publish the concrete immutable artifact selection for ISA and single review."""
import pathlib,json,hashlib,subprocess,datetime,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2181-f2';M=W/'metadata/tasks/T2181';M.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=read(O/'verification.json');p=read(O/'receipt.json');d=read(O/'accumulated-delta.json');s=read(O/'startup-dossier.json');assert v['link']==v['check_nro']==v['qemu']=='PASS'
files=[O/n for n in v['artifacts']]+[O/'libvideocore-f2.a',O/'link-command.json',O/'link-index.json',O/'configuration.json',O/'CUSA19500-submit-draw-interval.cfg',O/'objects.json',O/'recipe.json',O/'qemu.json',O/'check_nro.log',O/'startup-dossier.json',O/'accumulated-delta.json',O/'receipt.json']
for x in read(O/'objects.json')['objects']:files += [pathlib.Path(x['path']),pathlib.Path(x['receipt'])]
manifest={str(f.relative_to(R)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in files}
h=dict(task='T2181',status='READY_ISA_AND_SINGLE_REVIEW',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_integration_commit=v['source_commit'],files=manifest,renderer_members=p['members'],reference_F1=d['reference_F1_nro'],configuration=v['configuration'],gates=dict(link='PASS',QEMU64='PASS',check_nro='PASS',startup=s['status'],ISA='PENDING_E1',review='PENDING_INVESTIGADOR',graphics='PENDING_SWITCH2',measurement='PENDING_COMPARABLE_CPU_OR_MEMORY'),scope='sinPicked sinBucket, accumulated F2 candidate; not an accepted optimization',limits=['No FTP performed; OFF config must accompany future installation.','Inherited corpus and historical provenance gaps remain; no global provenance PASS.'])
for target in [O/'handoff.json',M/'handoff.json']:target.write_text(json.dumps(h,indent=2)+'\n')
for name in ['configuration.json','accumulated-delta.json','verification.json','startup-dossier.json','link-command.json','qemu.json']:shutil.copy2(O/name,M/name)
print(json.dumps(dict(status=h['status'],files=len(files),nro=v['artifacts']['F2-sinBucket-ME1.nro']),indent=2))
