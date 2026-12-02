"""Compile the pending T2095 parser against upstream SharpFetch without inheriting its branch."""
from pathlib import Path
import subprocess,json,sys,hashlib,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2107-sharp-fetch');R=O/'source';W=Path('/tmp/me1-build/t2107');C=O/'compatibility';C.mkdir(exist_ok=True);repo='/mnt/v/masseffect/me1-sw2';commit='f09f6a564fba901078b1af163bc1cdd8da52c808'
inputs=[]
for ext in ['cpp','h']:
 gp='renderer/base133/base/shader_recompiler/frontend/fetch_shader.'+ext;dest=C/'shader_recompiler/frontend'/('fetch_shader.'+ext);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(['git','-C',repo,'show',commit+':'+gp]));inputs.append((gp,str(dest)))
command=next(r['command'] for r in json.loads((O/'commands.json').read_text()) if r['label']=='tracking-control');command.insert(1,'-I'+str(O/'upstream-overlay'));command.insert(1,'-I'+str(C));command[command.index('-c')+1]=inputs[0][1];command[command.index('-o')+1]=str(W/'parser-compatibility.o')
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rec,rc,stdout,stderr=compile_with_receipt(object_path=str(W/'parser-compatibility.o'),receipt_path=str(O/'parser-compatibility.receipt.json'),command=command,source_repo=repo,source_commit=commit,sources=[inputs[0]],headers=[inputs[1]]);(O/'parser-compatibility.log').write_text(stdout+stderr);assert rc==0,stderr[-2000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers']);shutil.copy2(W/'parser-compatibility.o',O/'parser-compatibility.o')
r=dict(status='PASS_COMPILE_COMPATIBILITY_ONLY',parser_commit=commit,history_inherited=False,resource_header_sha256=hashlib.sha256((O/'upstream-overlay/shader_recompiler/resource.h').read_bytes()).hexdigest(),object_sha256=rec['object']['sha256'],ready=False,limitation='Does not activate or run Discover -> Flatten -> Patching.');(O/'parser-compatibility.json').write_text(json.dumps(r,indent=2));print(r['status'])
