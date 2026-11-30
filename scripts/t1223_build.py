"""T1223 (LTO runtime y HLE): baseline certification, then isolated -flto build."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
from t1223_prepare import R,O,T,sha,write
from t1223_elf_compare import elf,compare

def main():
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['normal','lto']);a=p.parse_args()
 inputs=json.loads((O/'inputs.json').read_text());results=[]
 for x in inputs['files'].values():assert sha(x['frozen'])==x['sha256'],x['frozen']
 if a.stage=='lto':
  normal=json.loads((O/'normal-receipt.json').read_text());assert normal['status']=='PASS_NORMALIZED'
 for row in inputs['objects']:
  name=row['name'];dst=O/a.stage/name;assert not dst.exists(),dst
  assert sha(row['source'])==row['source_sha256'];assert sha(O/'originals'/name)==row['original_sha256']
  args=row['base_arguments']+(['-flto'] if a.stage=='lto' else [])+['-MF',str(dst)+'.d','-c',row['source'],'-o',str(dst)]
  z=subprocess.run(args,cwd=O,capture_output=True,text=True);(O/'logs'/(a.stage+'-'+name+'.log')).write_text(z.stdout+z.stderr)
  rec=dict(name=name,command=args,cwd=str(O),returncode=z.returncode,source_sha256=row['source_sha256'],original_sha256=row['original_sha256'])
  if z.returncode==0:
   rec['output_sha256']=sha(dst)
   if a.stage=='normal':
    cmp=compare(elf(O/'originals'/name),elf(dst));write(O/'comparisons'/(name+'.json'),cmp);rec['status']=cmp['status'];rec['byte_identical']=rec['output_sha256']==row['original_sha256']
   else:
    e=elf(dst);rec['lto_sections']=[s['name'] for s in e['sections'] if s['name'].startswith('.gnu.lto_')];rec['status']='PASS_LTO' if rec['lto_sections'] else 'MISSING_LTO'
  else:rec['status']='COMPILE_FAILED'
  results.append(rec);write(O/(a.stage+'-receipt.json'),dict(status='IN_PROGRESS',objects=results))
  print(a.stage,name,rec['status'],flush=True)
 write(O/(a.stage+'-receipt.json'),dict(status=('PASS_NORMALIZED' if a.stage=='normal' else 'PASS_LTO') if all(x['status']==('PASS_NORMALIZED' if a.stage=='normal' else 'PASS_LTO') for x in results) else 'BLOCKED',objects=results))
if __name__=='__main__':main()
