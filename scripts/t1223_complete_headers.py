"""Complete system headers omitted by historical -MMD; keep all frozen files."""
from pathlib import Path
import json,shutil
from t1223_prepare import O,F,write,sha

def main():
 x=json.loads((O/'inputs.json').read_text());shutil.copy2(O/'inputs.json',O/'inputs-first-pass.json')
 for root in [Path('/opt/devkitpro/devkitA64/aarch64-none-elf/include'),Path('/opt/devkitpro/devkitA64/lib/gcc/aarch64-none-elf/15.2.0/include')]:
  for p in root.rglob('*'):
   if not p.is_file():continue
   dst=F/str(p).lstrip('/')
   if dst.exists():continue
   dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst);x['files'][str(p)]=dict(source=str(p),sha256=sha(dst),frozen=str(dst),reason='System header omitted from historical -MMD dependencies')
 for row in x['objects']:
  if row['name']=='lift_audio3d.o':
   inc=F/'opt/devkitpro/devkitA64/aarch64-none-elf/include/c++/15.2.0'
   # Match compiler C++ include search order before the standard C headers.
   pos=row['base_arguments'].index('-isystem')
   row['base_arguments'][pos:pos]=sum((['-isystem',str(inc/d)] for d in ['.','aarch64-none-elf','backward']),[])
 write(O/'inputs.json',x)
 shutil.copy2(O/'normal-receipt.json',O/'normal-first-pass.json')
 print('FROZEN TOTAL',len(x['files']),flush=True)
if __name__=='__main__':main()
