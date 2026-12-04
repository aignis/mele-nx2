from pathlib import Path
import json,hashlib,subprocess,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3134';B=Path('/tmp/me1-build/t3134');C=R/'out/t3125';G=['git','--git-dir='+str(R/'.git')]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=json.loads((O/'receipt.json').read_text());identity=json.loads((C/'identity.json').read_text());isa=R/'out/t3126/receipt.json';a=json.loads(isa.read_text());assert a['status']=='PASS_ISA_ONLY' and a['nro_sha256']==d['nro_sha256']==sha(C/'T3125-manual-ticket-cpu.nro');assert a['elf_sha256']==sha(C/'switch-nx2.elf')
selected=identity['selected'];rows=json.loads((C/'delta.json').read_text())['rows']+json.loads((R/'out/t3082/objects.json').read_text())['objects']
profile=next(x for x in json.loads((R/'out/t3049-build/objects.json').read_text())['objects'] if x['member']=='t3018_profile.o');rows.append(profile)
linked=[]
for row in rows:
 assert sha(row['receipt'])==row['receipt_sha256'];assert sha(row['path'])==row['sha256'];rec=json.loads(Path(row['receipt']).read_text())
 if row['member'].endswith('liverpool.cpp.o'):
  lib=next(p for p in selected if 'libvideocore-' in p);assert sha(lib)==selected[lib];actual=hashlib.sha256(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',lib,row['member']])).hexdigest();assert actual==row['sha256']
 else:assert selected[row['path']]==row['sha256']
 for x in rec['sources']:assert sha(B/'source'/x['git_path'])==x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
 linked.append(dict(member=row['member'],sha256=row['sha256'],receipt_sha256=row['receipt_sha256']))
for name in ['trigger.cpp','facade.c','trigger']:shutil.copy2(B/name,O/('bank-'+name))
x=json.loads((O/'admission-analysis.json').read_text());assert x['status']=='SEALED_ADMISSION_PREFIX_ONLY' and x['transport']['frames']==3 and x['submits']==3
result=json.loads((O/'preserved-reader-result.json').read_text());assert result['status']=='COMPLETE'
d.update(selected_objects=linked,isa_receipt_sha256=sha(isa),preserved_reader_result_sha256=sha(O/'preserved-reader-result.json'),capture_footer_status=x['status'],generated_sources={n:sha(O/n) for n in ['bank-trigger.cpp','bank-facade.c']},preserved_bank_elf_sha256=sha(O/'bank-trigger'),reproduction='python3 scripts/t3134/test.py && python3 scripts/t3134/finalize.py',disk={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'C_free':shutil.disk_usage('/mnt/c').free,'V_free':shutil.disk_usage('/mnt/v').free})
(O/'receipt.json').write_text(json.dumps(d,indent=2)+'\n')
print('PASS exact selected objects, inherited profile/HUD sources, sealed capture and preserved T3129 COMPLETE')
