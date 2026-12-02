from pathlib import Path
import json,hashlib,subprocess,shutil,datetime
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1957-thor-console-load';D=W/'out/t1957-thor-console-load';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'launch-manifest.json').read_text());source=m['source_commit'];checks=[]
for n in ['main.c','witness.h','decode.h','heap_probe.c','heap_abi.h']:
 p=W/'scripts/t1957'/n;blob=subprocess.check_output(['git','-C',str(R),'show',source+':scripts/t1957/'+n]);assert p.read_bytes()==blob
 checks.append(dict(path='scripts/t1957/'+n,sha256=sha(p),matches_declared_blob=True))
verification=json.loads((O/'collection-verification.json').read_text());assert verification['all_verified']
for x in verification['files']:assert sha(x['local'])==x['sha256']
delivery=json.loads((O/'delivery.json').read_text());assert all(x['expected']==x['original']==x['seed']==x['after'] for x in delivery['save_checks'])
diag=json.loads((O/'malloc-diagnosis.json').read_text());assert diag['cause'].startswith('PROVEN_IMMEDIATE_REJECTION')
files=['manifest.json','main-receipt.json','heap_probe-receipt.json','test.json','heap-test.json','qemu.log','heap-qemu.log','qemu-guards.json','collection-verification.json','startup-proof.json','device/trap-guard.jsonl','device/startup.log.gz','device/world-witness.jsonl','device/application-witness.jsonl','lift-host-thor133-t1957','main.o','heap_probe.o','save-inventory.json','seed-proof.json','heap-binding.json','malloc-diagnosis.json','trap-diagnosis.json','delivery.json']
receipt=dict(task='T1957',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_commit=source,source_blob_checks=checks,artifacts=[dict(path='out/t1957-thor-console-load/'+n,bytes=(O/n).stat().st_size,sha256=sha(O/n)) for n in files],provenance='PARTIAL_DIAGNOSTIC; inherited objects retained by hash without new source-to-object accreditation',one_game_attempt=True,all_15_originals_unchanged=True,space=dict(C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,Ubuntu_vhdx_bytes=Path('C:/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx').stat().st_size),scope='Host main.o and observer only; no allocator replacement, guard relaxation, Switch change, FTP, full rebuild or second Thor attempt',validation=dict(before_Thor='Trap and heap QEMU suites passed against source 71d9da56; run.py required both PASS and matching source commit before launch',after_Thor='Directed heap-only geometry replay passed at 5abb61cd; heap-test.json and heap-qemu.log now describe this expanded replay',limitation='Earlier heap test files were replaced by the expanded replay; prelaunch PASS is recorded in agent execution trace, not a second retained log'))
(O/'closure-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
for n in ['closure-receipt.json','delivery.json','malloc-diagnosis.json','heap-binding.json','trap-diagnosis.json','collection-verification.json','main-receipt.json','heap_probe-receipt.json','test.json','heap-test.json','qemu.log','heap-qemu.log','qemu-guards.json','manifest.json','save-inventory.json','seed-proof.json']:
 shutil.copyfile(O/n,D/n)
p=json.loads((D/'trap-diagnosis.json').read_text())
for g in p['guard_records']:g['code_hex_sha256']=hashlib.sha256(bytes.fromhex(g.pop('code_hex'))).hexdigest()
(D/'trap-diagnosis.json').write_text(json.dumps(p,indent=2)+'\n')
p=json.loads((O/'startup-proof.json').read_text());p.pop('application_witnesses',None);(D/'startup-proof-summary.json').write_text(json.dumps(p,indent=2)+'\n')
print('FINALIZED',len(files),'artifacts; originals 15 intact; source blobs match')
