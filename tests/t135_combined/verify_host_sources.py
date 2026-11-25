"""Reject a cached host built with a stale GNM generator before reserving QEMU."""
from pathlib import Path
import hashlib,json
INPUTS=('scripts/patch_pm4_driver.py','runtime/bare/gnm/gnm_driver.c','runtime/host/Makefile','runtime/host/host_timer_patch.sed')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snapshot(root,project):
 rows=[]
 for rel in INPUTS:
  a=Path(root)/rel;b=Path(project)/rel
  if sha(a)!=sha(b):raise RuntimeError('STALE_HOST_GENERATOR_SNAPSHOT: '+rel)
  rows.append(dict(relative=rel,sha256=sha(a)))
 return rows
def verify(manifest):
 b=json.loads(Path(manifest).read_text());rows=b.get('generator_inputs')
 if not rows:raise RuntimeError('HOST_GENERATOR_PROVENANCE_MISSING: rebuild the host from frozen sources')
 for row in rows:
  for base in [b['source_root'],b['project']]:
   if sha(Path(base)/row['relative'])!=row['sha256']:raise RuntimeError('STALE_HOST_GENERATOR: '+row['relative'])
 generated=b['generated_gnm']
 if sha(generated['path'])!=generated['sha256']:raise RuntimeError('GENERATED_GNM_CHANGED')
 return True
