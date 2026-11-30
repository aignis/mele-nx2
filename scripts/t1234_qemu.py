"""T1234 (contrato com?n de imports): real rows and actual consumer under QEMU.
Normal matrix must pass before any corrected LTO object is built.
"""
from pathlib import Path
import argparse,json,struct,subprocess
from t1234_prepare import R,O,sha,write
from t1223_elf_compare import elf

def command(args,log,cwd):
 z=subprocess.run(list(map(str,args)),cwd=cwd,capture_output=True,text=True);log.write_text(z.stdout+z.stderr);return z

def main():
 p=argparse.ArgumentParser();p.add_argument('--lto',action='store_true');p.add_argument('--tag');p.add_argument('--combined',type=Path);p.add_argument('--producer',type=Path);a=p.parse_args()
 d=O/('qemu-'+a.tag if a.tag else 'qemu-lto' if a.lto else 'qemu-normal');d.mkdir(exist_ok=False)
 x=json.loads((O/'producer-rows.json').read_text());rows=x['rows'];root=O/'snapshot/home/icasula/e2-t72-all-in-one'
 expected=['#define EXPECTED_COUNT '+str(len(rows))+'u','#define EXPECTED_SELECTED '+str(sum(r['type']==7 for r in rows))+'u','#define EXPECTED_MAX_ADDRESS '+str(max(r['vaddr'] for r in rows))+'ULL','static const struct { uint64_t vaddr; uint32_t type; const char *name; } expected[] = {']
 expected += ['{'+str(r['vaddr'])+'ULL,'+str(r['type'])+','+json.dumps(r['name'])+'},' for r in rows];expected+=['};'];(d/'expected_rows.h').write_text('\n'.join(expected)+'\n')
 cc=['aarch64-linux-gnu-gcc','-static','-O2','-ffunction-sections','-fdata-sections','-I'+str(root/'out/pd3-gen'),'-I'+str(root/'out/codex-imports/final'),'-I'+str(d)]
 build=cc+['-c',R/'tests/t1234/consumer_gate.c','-o',d/'gate.o'];z=command(build,d/'compile.log',d);assert z.returncode==0,z.stderr
 pairs=[('original-original',O/'originals/imports_gen.o',O/'originals/lift_dispatch.o'),('corrected-original',O/'normal/imports_gen.o',O/'originals/lift_dispatch.o'),('original-corrected',O/'originals/imports_gen.o',O/'normal/lift_dispatch.o'),('corrected-corrected',O/'normal/imports_gen.o',O/'normal/lift_dispatch.o')]
 if a.producer:pairs=[('regenerated-corrected',a.producer,O/'normal/lift_dispatch.o')]
 if a.lto:pairs=[('corrected-lto',a.combined or O/'strict-link/combined.o',None)]
 elif not a.producer:
  # Mutate only copies; negative fixtures remain explicitly synthetic corruptions.
  source=O/'normal/imports_gen.o';e=elf(source);s=next(s for s in e['symbols'] if s['name']=='import_slots');data=bytearray(source.read_bytes());raw=struct.unpack_from('<16sHHIQQQIHHHHHH',data);headers=[struct.unpack_from('<IIQQQQIIQQ',data,raw[6]+i*raw[11]) for i in range(raw[12])];sec=next(i for i,q in enumerate(e['sections']) if q['name']==s['section']);offset=headers[sec][4]+s['value']
  for tag,at,value in [('bad-address',offset,rows[0]['vaddr']^8),('bad-type',offset+8,rows[0]['type']^6)]:
   b=bytearray(data);struct.pack_into('<Q',b,at,value);f=d/(tag+'.synthetic.o');f.write_bytes(b);pairs.append((tag,f,O/'normal/lift_dispatch.o'))
 runs=[]
 for tag,producer,consumer in pairs:
  exe=d/tag;args=cc+['-Wl,--gc-sections',d/'gate.o',producer]+([consumer] if consumer else [])+['-o',exe]
  z=command(args,d/(tag+'-link.log'),d);assert z.returncode==0,(tag,z.stderr)
  run=['qemu-aarch64-static','-cpu','max',exe];z=command(run,d/(tag+'-qemu.log'),d)
  negative=tag.startswith('bad-');assert (z.returncode!=0) if negative else (z.returncode==0),(tag,z.stdout,z.stderr)
  runs.append(dict(tag=tag,synthetic_corruption=negative,producer_sha256=sha(producer),consumer_sha256=sha(consumer) if consumer else None,link_command=list(map(str,args)),run_command=list(map(str,run)),returncode=z.returncode,stdout=z.stdout))
  print(tag,'EXPECTED_REJECTION' if negative else 'PASS',flush=True)
 write(d/'receipt.json',dict(status='PASS',rows=len(rows),selected_type7=sum(r['type']==7 for r in rows),configuration='Production Switch objects; Linux static harness, empty auxiliary fast map, trapped unused fast functions, zero object imports. Guest import patching executes actual lift_patch_imports.',limitations='Not Horizon or whole NRO execution; GPU/system services excluded.',runs=runs))
if __name__=='__main__':main()
