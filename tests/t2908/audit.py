"""Audit archived source identity separately from generated/transformed bank inputs."""
from pathlib import Path
import subprocess,json,hashlib,sys
out=Path(sys.argv[1]);r=json.loads((out/'receipt.json').read_text());s=out/'source';g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];rows=[];derived=[]
for path,h in r['inputs'].items():
 pin=r['commit'] if path.startswith(('runtime/cpp/','tests/t2908/')) else r['base']
 # Reference assembly is a template populated with an unchanged production slice.
 if path=='tests/t2908/reference.S' or not path.startswith(('runtime/','scripts/','tests/')):derived.append(path);continue
 raw=subprocess.check_output([*g,'show',pin+':'+path]);bh=hashlib.sha256(raw).hexdigest();assert bh==h,path
 rows.append(dict(path=path,commit=pin,blob_sha256=bh,compiled_input_sha256=h))
ref=s/'tests/t2908/reference.S';chunk=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated/chunk_038.cpp')
result=dict(status='SOURCE_IDENTITIES_MATCH_OBJECT_PROVENANCE_PARTIAL',matched=len(rows),sources=rows,derived_inputs=derived,emitted_chunk_sha256=hashlib.sha256(chunk.read_bytes()).hexdigest(),limitations=['Derived inputs follow run.py transformations, not identical Git blobs.','Object-level source-to-object provenance not globally accredited; no global provenance PASS.'])
(out/'source-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(rows))
