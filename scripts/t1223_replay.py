"""Rebuild sealed T1223 (LTO runtime y HLE) payload without mutable source trees.
python t1223_replay.py --inputs /path/to/out/t1223 --out NEW_DIRECTORY
Optional --object guest_context.o limits reproduction to one translation unit.
Normal results must match allocated bytes/symbols/relocations of exact84 originals.
"""
from pathlib import Path
import argparse,json,subprocess,hashlib
from t1223_elf_compare import elf,compare

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--object');a=p.parse_args()
 source=a.inputs.resolve();x=json.loads((source/'inputs.json').read_text());old=Path(x['objects'][0]['source'].split('/snapshot/')[0])
 def local(s):return s.replace(str(old),str(source))
 for item in x['files'].values():assert sha(local(item['frozen']))==item['sha256']
 tools=json.loads((source/'tools.json').read_text())
 for name in ['gcc','g++','ld','liblto_plugin.so','lto1','collect2','lto-wrapper']:assert sha(tools[name]['path'])==tools[name]['sha256'],name
 a.out.mkdir(parents=True,exist_ok=False);results=[]
 for row in x['objects']:
  if a.object and a.object!=row['name']:continue
  original=source/'originals'/row['name'];assert sha(original)==row['original_sha256']
  for stage in ['normal','lto']:
   dst=a.out/(stage+'-'+row['name']);args=[local(s) for s in row['base_arguments']]+(['-flto'] if stage=='lto' else [])+['-MF',str(dst)+'.d','-c',local(row['source']),'-o',str(dst)]
   z=subprocess.run(args,cwd=a.out,capture_output=True,text=True);(a.out/(stage+'-'+row['name']+'.log')).write_text(z.stdout+z.stderr);assert z.returncode==0,row['name']
   rec=dict(name=row['name'],stage=stage,command=args,sha256=sha(dst))
   if stage=='normal':rec['comparison']=compare(elf(original),elf(dst));assert rec['comparison']['status']=='PASS_NORMALIZED',row['name']
   else:assert any(s['name'].startswith('.gnu.lto_') for s in elf(dst)['sections'])
   results.append(rec);print(stage,row['name'],'PASS',flush=True)
 assert results,'No selected object';(a.out/'receipt.json').write_text(json.dumps(dict(status='PASS',objects=results),indent=2)+'\n')
if __name__=='__main__':main()
