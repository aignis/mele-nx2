from pathlib import Path
import hashlib,json,subprocess
import sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[json.loads(l) for l in (O/'functions.jsonl').open()]
counts=[dict(function=hex(r['Entry']),source=r['Source'],decoded_end=hex(r['End']),bound=hex(r['Ceiling']),unwind=r['Unwind'],blocks=r['Blocks'],tables=len(r['Tables'] or {}),target_relations=sum(map(len,(r['Tables'] or {}).values())),raw_label_gaps=sum(map(len,r['Missing'].values())),changed=False,capped=bool(r['Cap'])) for r in rows]
(O/'functions.json').write_text(json.dumps(counts,separators=(',',':')))
ref=O.parent/'126-jumptable-savedata-prepared'
inputs=[ref/'identity-effective.json',ref/'receipt.json',O.parent/'126-cpu-jumptable/receipt.json',O.parent/'126-savedata-fix/binding.json',Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/LTCG-BioGame.elf')]
(O/'inputs.json').write_text(json.dumps([dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in inputs],indent=2))
result=json.loads((O/'result.json').read_text());assert result['additional_proven_targets']==0
receipt=dict(task='T1504 (corpus table recovery)',delivery='V:/masseffect/me1-sw2/out/127-cpu-jumptables',ready=True,recompiler_fixture_commit='5793054bb91ba193cca990e24f585e2314c9fe41',project_commit=subprocess.check_output(['git','-C','/home/icasula/e1-t1504-jumptables','rev-parse','HEAD'],text=True).strip(),action='retain exact 126; empty delta',replacements=[],new_targets=[],changed_functions=[],runtime_changed=False,global_dispatch_changed=False,reference_identity_sha256=sha(ref/'identity-effective.json'),result=result,scope='Existing e32103bf production recoverer, bounded by real ME1 unwind metadata and corpus entries; T1501 pending and not included; not total indirect dispatch coverage',qemu='No changed executable code; no duplicated T1490 tests',project_worktree='/home/icasula/e1-t1504-jumptables')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS');(O/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(O).as_posix()}\n' for p in files))
print('manifest files',len(files),'empty delta ready')
