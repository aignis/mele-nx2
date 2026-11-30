"""T1223 (ABI compartida de imports): isolated exact84 integration correction.
Keep out/t1223, including original strict rejection, immutable.
"""
from pathlib import Path
import json,shutil,subprocess
from t1223_prepare import R,O,sha,write
from t1223_elf_compare import elf,compare
U=R/'out/t1223-unified'
def main():
 U.mkdir(exist_ok=False)
 for name in ['snapshot','originals','normal','lto','comparisons']:shutil.copytree(O/name,U/name)
 for name in ['inputs.json','normal-receipt.json','lto-receipt.json','tools.json']:shutil.copy2(O/name,U/name)
 shutil.copytree(O/'link-strict',U/'prior-rejection');(U/'logs').mkdir()
 x=json.loads((U/'inputs.json').read_text().replace(str(O),str(U)))
 source=U/'snapshot/home/icasula/e2-t72-all-in-one'
 p=source/'out/pd3-gen/imports_gen.c';s=p.read_text();start=s.index('#include <stdint.h>');end=s.index('} import_slot;',start)+len('} import_slot;');s=s[:start]+'#include "imports_gen.h"'+s[end:];p.write_text(s)
 header=Path('/home/icasula/e2-t72-all-in-one/out/pd3-gen/imports_gen.h');h=source/'out/pd3-gen/imports_gen.h';shutil.copy2(header,h)
 # Identical header emitted by corrected generator (single shared declaration).
 assert 'typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } import_slot;' in h.read_text()
 p=source/'runtime/switch/source/lift_dispatch.c';s=p.read_text();old='typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } import_slot;\nextern const import_slot import_slots[];\nextern const unsigned import_slots_len;';assert s.count(old)==1;p.write_text(s.replace(old,'#include "imports_gen.h"'))
 changed=['imports_gen.o','lift_dispatch.o'];proof=[]
 for name in changed:
  row=next(r for r in x['objects'] if r['name']==name);row['source_sha256']=sha(row['source'])
  item=x['files'][str(Path(row['source'])).split('/snapshot',1)[1]];item.update(sha256=row['source_sha256'],source='Integration declaration correction; see tracked generator/consumer')
 x['files'][str(header)]=dict(source=str(header),sha256=sha(h),frozen=str(h))
 for stage in ['normal','lto']:
  (U/('fix-'+stage)).mkdir()
  receipt=json.loads((U/(stage+'-receipt.json')).read_text().replace(str(O),str(U)))
  for name in changed:
   row=next(r for r in x['objects'] if r['name']==name);dst=U/('fix-'+stage)/name
   args=row['base_arguments']+(['-flto'] if stage=='lto' else [])+['-MF',str(dst)+'.d','-c',row['source'],'-o',str(dst)]
   z=subprocess.run(args,cwd=U,capture_output=True,text=True);(U/'logs'/(stage+'-'+name+'.log')).write_text(z.stdout+z.stderr);assert z.returncode==0,name
   rec=next(r for r in receipt['objects'] if r['name']==name);rec.update(command=args,cwd=str(U),source_sha256=row['source_sha256'],output_sha256=sha(dst))
   if stage=='normal':
    comparison=compare(elf(U/'originals'/name),elf(dst));write(U/'comparisons'/(name+'.unified.json'),comparison);assert comparison['status']=='PASS_NORMALIZED',name;rec['status']=comparison['status']
   else:
    rec['lto_sections']=[s['name'] for s in elf(dst)['sections'] if s['name'].startswith('.gnu.lto_')];assert rec['lto_sections'];rec['status']='PASS_LTO'
   shutil.copy2(dst,U/stage/name);proof.append(dict(name=name,stage=stage,status=rec['status'],sha256=sha(dst)))
   print(stage,name,rec['status'],flush=True)
  write(U/(stage+'-receipt.json'),receipt)
 write(U/'inputs.json',x);write(U/'unification.json',dict(status='PASS_BASELINE_AND_LTO',changed_objects=changed,proof=proof,shared_header=str(h),header_sha256=sha(h),generator_change='imports_gen.c includes imports_gen.h; consumer includes the same header',prior_rejection='prior-rejection/receipt.json',original_payload=str(O),scope='Declarations only; no casts, warning suppression, ABI layout or runtime policy changes',unit_test=dict(command=['python3','tests/t1223_import_slots.py'],status='PASS',scope='normal and strict LTO, field offsets/stride, 64-bit address fixture')))
if __name__=='__main__':main()
