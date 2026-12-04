"""Persist compact receipts and bind canonical raw evidence; no binary publication."""
from pathlib import Path
import json,shutil,hashlib,subprocess,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2819');M=W/'metadata/tasks/T2819';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((O/'supervisor.json').read_text())['state']=='COMPLETE'
for n in ['validation.json','build.json','bridge-generated.receipt.json','probe.receipt.json','bridge-generated-identity.json','disk.json']:shutil.copyfile(O/n,M/n)
paths=[O/n for n in ['bridge.S','bridge.o','probe.o','bridge-generated.receipt.json','probe.receipt.json','evaluation.json','validation.json','supervisor.json','build.json','default-counter-test.log','enabled-counter-test.log','on/thor.elf','on/thor.map','on/receipt.json','on/probe-proof.json']]
for d in sorted(O.glob('run-a1-*')):
 paths += [d/n for n in ['snapshots.jsonl','results.json','result.json','clocks.jsonl','startup-proof.json','thor-manifest.json','device/startup.log.gz']]
 if (d/'route-snapshots.jsonl').exists():paths.append(d/'route-snapshots.jsonl')
index=dict(task='T2819',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),state='COMPLETE_NINE_WINDOWS',instrumentation_commit=json.loads((O/'build.json').read_text())['commit'],artifacts=[dict(path=p.as_posix().replace('V:/masseffect/me1-sw2/',''),bytes=p.stat().st_size,sha256=sha(p)) for p in paths],limits=['Partial diagnostic composition: original 512 non-bridge objects retained by hash; no whole-program source-object provenance.','No optimization, runtime integration or NRO; diagnostic sources only under scripts/t2819.','ON costs are intrusive and DVFS differs; uninstrumented per-handler costs cannot be inferred.'])
(M/'identity.json').write_text(json.dumps(index,indent=2));(O/'identity.json').write_text(json.dumps(index,indent=2));print('PERSISTED',len(paths),'canonical artifacts')
