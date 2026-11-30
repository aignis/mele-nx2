"""T1234 (contrato com?n de imports): exact84 copies and non-LTO correction."""
from pathlib import Path
import hashlib,json,re,shutil,struct,subprocess,sys
from t1223_elf_compare import elf,compare
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1223-lto/out/t1223');O=R/'out/t1234'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def main():
 O.mkdir(parents=True,exist_ok=False)
 for name in ['snapshot','originals']:shutil.copytree(B/name,O/name)
 for d in ['normal','lto','logs','comparisons','generated-contract']: (O/d).mkdir()
 x=json.loads((B/'inputs.json').read_text().replace(str(B),str(O)))
 for item in x['files'].values():assert sha(item['frozen'])==item['sha256']
 original=O/'snapshot/home/icasula/e2-t72-all-in-one/out/pd3-gen/imports_gen.c';text=original.read_text()
 rows=[dict(vaddr=int(a,16),type=int(t),name=n) for a,t,n in re.findall(r'^    \{ 0x([0-9a-f]+), (\d+), .*?, "(.*)" \},$',text,re.M)];assert len(rows)==3657
 e=elf(O/'originals/imports_gen.o');sym=next(s for s in e['symbols'] if s['name']=='import_slots');sec=next(s for s in e['sections'] if s['name']==sym['section']);data=sec['data'][sym['value']:sym['value']+sym['size']];assert len(data)==32*len(rows)
 for i,row in enumerate(rows):
  address,kind=struct.unpack_from('<QQ',data,i*32);assert (address,kind)==(row['vaddr'],row['type']),(i,row,address,kind)
 write(O/'producer-rows.json',dict(source_sha256=sha(original),original_object_sha256=sha(O/'originals/imports_gen.o'),row_count=len(rows),rows=rows,table_sha256=hashlib.sha256(data).hexdigest(),max_address=max(r['vaddr'] for r in rows),note='Addresses/types parsed independently from real initializers, then checked against all 3657 records of exact84 production object. Addresses below 2^32 and types below 2^32 make historical padding bytes identical to canonical ABI.'))
 # Generate the common contract from the tracked producer; this fixture is synthetic.
 g=O/'generated-contract';write(g/'manifest.json',dict(imports=[dict(vaddr=0x123456789abc,type=7,nid='testA'),dict(vaddr=0x2200048,type=1,nid='testB')]))
 (g/'names.csv').write_text('testA TestA\ntestB TestB\n')
 subprocess.run([sys.executable,str(R/'tools/gen_imports.py'),str(g/'manifest.json'),str(g/'names.csv'),str(g)],check=True)
 root=O/'snapshot/home/icasula/e2-t72-all-in-one';header=root/'out/pd3-gen/imports_gen.h';shutil.copy2(g/'imports_gen.h',header)
 start=text.index('#include <stdint.h>');end=text.index('} import_slot;',start)+len('} import_slot;');original.write_text(text[:start]+'#include "imports_gen.h"'+text[end:])
 after=original.read_text();assert re.findall(r'^    \{.*$',text,re.M)==re.findall(r'^    \{.*$',after,re.M),'row initializer/order changed'
 p=root/'runtime/switch/source/lift_dispatch.c';s=p.read_text();old='typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } import_slot;\nextern const import_slot import_slots[];\nextern const unsigned import_slots_len;';assert s.count(old)==1;p.write_text(s.replace(old,'#include "imports_gen.h"'))
 changed=['imports_gen.o','lift_dispatch.o'];proof=[]
 for name in changed:
  row=next(r for r in x['objects'] if r['name']==name);row['source_sha256']=sha(row['source']);x['files'][str(Path(row['source'])).split('/snapshot',1)[1]].update(sha256=row['source_sha256'],source='T1234 shared generated contract')
  dst=O/'normal'/name;args=row['base_arguments']+['-MF',str(dst)+'.d','-c',row['source'],'-o',str(dst)]
  z=subprocess.run(args,cwd=O,capture_output=True,text=True);(O/'logs'/('normal-'+name+'.log')).write_text(z.stdout+z.stderr);assert z.returncode==0,name
  c=compare(elf(O/'originals'/name),elf(dst));write(O/'comparisons'/(name+'.json'),c);assert c['status']=='PASS_NORMALIZED',name
  proof.append(dict(name=name,command=args,original_sha256=sha(O/'originals'/name),output_sha256=sha(dst),status=c['status']));print(name,c['status'],flush=True)
 x['files']['/home/icasula/e2-t72-all-in-one/out/pd3-gen/imports_gen.h']=dict(source=str(g/'imports_gen.h'),frozen=str(header),sha256=sha(header))
 write(O/'inputs.json',x);write(O/'normal-receipt.json',dict(status='PASS_NORMALIZED',objects=proof,loaded_differences='None: allocated section bytes, sizes, offsets, flags, alignment, symbols and allocated relocations match exact84. Declaration/type/debug metadata changed only; detailed comparison includes all excluded differences.',row_initializers_identical=True,shared_header_sha256=sha(header),prior_rejection=str(B/'link-strict/receipt.json')))
 print('REAL PRODUCER ROWS',len(rows),flush=True)
if __name__=='__main__':main()
