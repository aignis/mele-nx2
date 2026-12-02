from pathlib import Path
import json,hashlib,struct,subprocess,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent;P=R/'out/night-20261201/I06-packed-cache'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rd=lambda p:json.loads(p.read_text())
v=rd(P/'verification.json');elf=R/v['artifacts']['elf_final']['path'];assert sha(elf)==v['artifacts']['elf_final']['sha256']
f=rd(P/'frozen-inputs.json');selected={Path(x['path']).name:x for x in f if Path(x['path']).name in ['lift_dispatch.o','lift_nro_io.o','sw_trampoline.o','dispatch_gen.o','ON.o']}
for x in selected.values():assert sha(Path(x['path']))==x['sha256']
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read'];b,ss,y,ph=read(elf)
def at(a,z):
 s=next(s for s in ss.values() if s[1]!=8 and s[3]<=a and a+z<=s[3]+s[5]);return b[s[4]+a-s[3]:s[4]+a-s[3]+z]
bindings=[]
for obj,functions in [('lift_dispatch.o',['lift_patch_imports']),('lift_nro_io.o',['lift_diag_toggle','lift_diag_block']),('sw_trampoline.o',['_recomp_call_shim']),('dispatch_gen.o',['recomp_lookup_guest'])]:
 ob,os,oy,_=read(Path(selected[obj]['path']));shoff=struct.unpack_from('<Q',ob,40)[0];osh=[struct.unpack_from('<IIQQQQIIQQ',ob,shoff+i*64) for i in range(struct.unpack_from('<H',ob,60)[0])]
 for fn in functions:
  sym=oy[fn];sec=osh[sym[2]];size=sym[4] or y[fn][4];assert size>0
  original=ob[sec[4]+sym[3]:sec[4]+sym[3]+size];final=at(y[fn][3],size);sites={}
  for z in osh:
   if z[1]==4 and z[7]==sym[2]:
    for off,info,add in struct.iter_unpack('<QQq',ob[z[4]:z[4]+z[5]]):
     if sym[3]<=off<sym[3]+size:sites[off-sym[3]]=info&0xffffffff
  unchanged=[i for i in range(0,size,4) if i not in sites];different=[i for i in unchanged if original[i:i+4]!=final[i:i+4]]
  bindings.append(dict(object=obj,function=fn,address=hex(y[fn][3]),bytes=size,final_symbol_bytes=y[fn][4],nonrelocated_instructions_exact=len(unchanged)-len(different),nonrelocated_mismatches=different,relocation_instruction_sites=sites,scope='Nonrelocation words and size exact; relocation targets inspected in saved final disassembly, not generic exhaustive relocation replay'))
linked=rd(P/'linked-quota-dispatch.json');assert linked['object_sha256']==selected['ON.o']['sha256'] and linked['all_relocated_bytes_equal'];assert at(y['_recomp_indirect_call'][3]+16,4)==bytes.fromhex('22fcdf88') and at(y['_recomp_indirect_call'][3]+32,4)==bytes.fromhex('22fcdf88')
(O/'binding.json').write_text(json.dumps(dict(ELF= v['artifacts']['elf_final'],objects=selected,functions=bindings,ASM_binding=dict(path=str((P/'linked-quota-dispatch.json').relative_to(R)),sha256=sha(P/'linked-quota-dispatch.json')),positions={n:y[n] for n in ['lift_fast_diag_block','recomp_sample_enabled']},limits=['Named symbols inventory, not exhaustive alias/dataflow reachability proof','llvm-nm initial batch returned1; absence of users is not asserted for unparsed archive/provider cases']),indent=2))
repo='/home/icasula/e1-spin-fastpath/src';sources={}
for n in ['runtime/switch/source/lift_dispatch.c','runtime/switch/source/lift_nro_io.c','runtime/switch/source/sw_trampoline.S']:
 data=subprocess.check_output(['git','-C',repo,'show','dcbcc1bc:'+n]);lines=data.decode().splitlines();hits=[i for i,l in enumerate(lines) if 'lift_fast_diag_block' in l];sources[n]=dict(commit='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707',blob_sha256=hashlib.sha256(data).hexdigest(),excerpts=[dict(line=i+1,text='\n'.join(lines[max(0,i-3):i+8])) for i in hits],source_object_binding='Inherited object hash only; no complete compiler receipt proving this blob produced inherited object')
for name,source,receipt in [('ASM','packed-cache-asm/candidate.S','packed-cache-asm/ON.receipt.json'),('generated','indirect-hash/dispatch_gen.c','indirect-hash/compile-receipt.json')]:
 q=R/'out/night-20261201';r=rd(q/receipt);sources[name]=dict(path=str((q/source).relative_to(R)),sha256=sha(q/source),receipt=str((q/receipt).relative_to(R)),receipt_sha256=sha(q/receipt),object=r['object'])
(O/'sources.json').write_text(json.dumps(sources,indent=2));print('BINDINGS',len(bindings),'PASS scoped; ELF',sha(elf),flush=True)
