#!/usr/bin/env python3
"""Seal local T721 recovery evidence without claiming unobserved graphics or OOM."""
from pathlib import Path
import hashlib,json,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t721';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip();remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/e2/t721-pc-runtime'],cwd=r,text=True).split()[0];assert remote==head
assert not subprocess.check_output(['git','status','--porcelain'],cwd=r,text=True).strip()
for row in json.loads((o/'cpu-inputs.json').read_text())['objects']:
 assert sha(Path(row['b1']['path']))==row['b1']['sha256']
resources=json.loads((o/'resources.json').read_text());assert sha(Path(resources['binary']))==resources['sha256']['binary']
runs={p.parent.name:json.loads(p.read_text()) for p in sorted(o.glob('run-real-*/result.json'))}
captures=[str(p) for p in [*o.glob('*/capture-verification.json'),*o.glob('*/present-*.capture.json')] if json.loads(p.read_text())['status']=='PASS']
d=dict(task='T721',source_commit=head,remote_verified=True,branch='e2/t721-pc-runtime',base='8b4b7ab6',status='CAPTURE_VERIFIED' if captures else 'PARTIAL_NO_PRESENT',resources=resources,runs=runs,verified_captures=captures,oom_reproduced=False,visual_quality='Observed intro image has block/green corruption; readback correctness does not establish rendering correctness',backend='QEMU AArch64 + actual Vulkan lavapipe (CPU implementation, not TORRE hardware GPU)',reader_observability=['Runtime entry/imports, FIOS paths/read positions and guest thread/HLE events','PM4 render job flip counters and Vulkan pipeline compiler logs','Existing GPU image-to-buffer PPM/RGBA readback only after a completed present'],unobserved=['No linked T257/T267 semantic state reader; environment flags alone do not prove menu/career or cartela state','No complete shared-library unwind with the SDK GDB','No Switch/Horizon OOM equivalence or TORRE discrete-GPU behavior'],paused_tree_clean=not subprocess.check_output(['git','-C','/home/icasula/e1-t590-native-inputs','status','--porcelain'],text=True).strip(),protected_corpus_untouched=True,no_NRO_changes=True)
d['evidence_sha256']={str(p):sha(p) for p in [o/'dependency-audit.json',o/'cpu-inputs.json',o/'link-inputs.json',o/'link-command.json',o/'srt-test.log',o/'debug-init-02/backtrace.txt',o/'debug-stall-01/backtrace.txt',o/'debug-stall-01/result.json']}
(o/'delivery.json').write_text(json.dumps(d,indent=2));print(json.dumps({k:d[k] for k in ['source_commit','status','oom_reproduced']},indent=2))
