from pathlib import Path
import json,subprocess
from t1223_prepare import O,write,sha
from t1223_elf_compare import elf,compare
x=json.loads((O/'inputs.json').read_text());receipt=json.loads((O/'normal-first-pass.json').read_text());results=[]
for old in receipt['objects']:
 if old['status']=='PASS_NORMALIZED':results.append(old);continue
 row=next(r for r in x['objects'] if r['name']==old['name']);dst=O/'normal'/row['name'];assert not dst.exists()
 args=row['base_arguments']+['-MF',str(dst)+'.d','-c',row['source'],'-o',str(dst)]
 z=subprocess.run(args,cwd=O,capture_output=True,text=True);(O/'logs'/('normal-retry-'+row['name']+'.log')).write_text(z.stdout+z.stderr)
 rec=dict(old,command=args,returncode=z.returncode)
 if z.returncode==0:
  comparison=compare(elf(O/'originals'/row['name']),elf(dst));write(O/'comparisons'/(row['name']+'.json'),comparison);rec.update(status=comparison['status'],output_sha256=sha(dst))
 else:rec['status']='COMPILE_FAILED'
 results.append(rec);print('retry',row['name'],rec['status'],flush=True)
write(O/'normal-receipt.json',dict(status='PASS_NORMALIZED' if all(r['status']=='PASS_NORMALIZED' for r in results) else 'BLOCKED',objects=results))
