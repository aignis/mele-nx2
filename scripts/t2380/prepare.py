"""Export committed bank source identities with native Git before crossing into WSL."""
import hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
paths=['runtime/bare/guest_context.S','runtime/bare/guest_context_abi.h','scripts/t2380/test.py','scripts/t2380/compose.py','scripts/t2380/prepare.py','scripts/t2357/barriers.py','scripts/t2357/test.py']
result=dict(commit=commit,sources={})
for relative in paths:
 blob=subprocess.check_output(['git','show',commit+':'+relative],cwd=root)
 actual=(root/relative).read_bytes()
 if not relative.startswith('runtime/'):assert blob==actual,relative
 result['sources'][relative]=dict(blob_sha256=hashlib.sha256(blob).hexdigest(),working_sha256=hashlib.sha256(actual).hexdigest(),**({'blob_hex':blob.hex()} if relative.startswith('runtime/') else {}))
(out/'source-inputs.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS immutable source inputs',commit)
