"""Collect the three immutable ISA verdicts into the versioned task receipt."""
from pathlib import Path
import hashlib,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3564');rows=[]
for label in ['F4','BLACKBOX','F1']:
 p=O/label/'verdict.json';r=json.loads(p.read_text());assert r['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
 rows.append(dict(variant=label,nro_sha256=r['nro_sha256'],verdict=str(p),verdict_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),linked_executable_spans=len(r['linked_spans']),unchanged_inputs=r['unchanged_inputs'],elf_nro_identical_executable_bytes=r['elf_nro_identical_executable_bytes']))
p=W/'metadata/tasks/T3564/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(dict(task='T3564',status='PASS_THREE_LINKED_ISA',variants=rows,limits='ISA gate only; no crash resolution, physical correctness/performance, ASC synchronization or full provenance claim.'),indent=2));print(json.dumps(rows,indent=2))
