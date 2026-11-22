"""Build small emitted producer/consumer and state fixtures, not the game corpus."""
import argparse,json,struct,subprocess,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--lifter',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--directed-of',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
image=bytearray(0x10000);lines=['.section __TEXT,__recomp_guest,regular,pure_instructions'];specs=[]
def fn(pc,parts,blocks=()):
 entry=pc;lines.extend(['.globl _fn_0x%x'%entry,'_fn_0x%x:'%entry])
 for part in parts:
  if pc==entry or pc in blocks:lines.append('L_fn_0x%x_loc_0x%x:'%(entry,pc))
  code=bytes.fromhex(part);image[pc:pc+len(code)]=code;lines.append('    // 0x%x: fixture bytes %s'%(pc,part));pc+=len(code)
 specs.append({'entry':hex(entry),'bytes':image[entry:pc].hex()})
def producer(entry,fp):
 parts=['f30f1007','0f57c9','0f2ec1'] if fp else ['8b07','83c001']
 at=entry+sum(len(bytes.fromhex(x)) for x in parts)
 parts+=['e8'+struct.pack('<i',0x7777-at-5).hex(),'b900200000','ffe1'];fn(entry,parts)
producer(0x1000,True);producer(0x1100,False)
consumer=['0f9a4704','b844332211','bbddccbbaa','0f4ac3','894708','7a06','c6470500','eb04','c6470501']
blocks=[0x2016,0x201c,0x2020]
if a.directed_of:
 consumer+=['0f90470c','b844332211','bbddccbbaa','0f40c3','894710','7006','c6471400','eb04','c6471401']
 blocks += [0x2036,0x203c,0x2040]
fn(0x2000,consumer+['c3'],blocks)
for pc,df in [(0x3000,'fd'),(0x3100,'fc')]:fn(pc,['dd07','0f6f4708','0fae5710',df,'c3'])
fn(0x3200,['d9fc','dd5718','0f7f4720','0fae5f28','9c','8f4730','d97f38','c3'])
lines+=['.globl _fn_0x7777','_fn_0x7777:','    adrp x0, _shim_review_crossing@PAGE','    add  x0, x0, _shim_review_crossing@PAGEOFF','    movz x1, #0x7777','    b    _recomp_call_shim']
(a.out/'image.bin').write_bytes(image);(a.out/'code_001.s').write_text('\n'.join(lines)+'\n');(a.out/'specs.json').write_text(json.dumps(specs,indent=2)+'\n')
exe=a.out/'relift.exe';subprocess.run(['go','build','-o',str(exe.resolve()),'./cmd/me1-cpu-check'],cwd=a.lifter,check=True)
r=subprocess.run([str(exe.resolve()),str((a.out/'image.bin').resolve()),str((a.out/'code_001.s').resolve()),str((a.out/'emitted').resolve())],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(a.out/'emit.txt').write_bytes(r.stdout);assert not r.returncode,r.stdout
subprocess.run([sys.executable,root/'tools/macho_asm_to_elf.py',a.out/'emitted/code_001.s',a.out/'elf.s'],check=True)
subprocess.run([sys.executable,root/'scripts/prepare_cpu_chunk.py',a.out/'elf.s',a.out/'cpu.s'],check=True)
print('EMITTED_CROSSING_FIXTURE_READY functions=7 guest_corpus_regenerated=0')
