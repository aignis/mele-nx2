import importlib.util,pathlib,struct,bisect,json,gzip,hashlib,collections
O=pathlib.Path('V:/masseffect/me1-sw2/out/barriers133/context-exclusivity')
spec=importlib.util.spec_from_file_location('analyzer',O/'analyze_barriers133.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
root=O.parents[1];elf=root/'133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf';b=elf.read_bytes();s,fs,ms=m.parse_elf_structure(b);cr,_=m.parse_map_corpus_and_dispatch(root/'133-savedata-names-prepared/133-savedata-names-ME1.map')
fa=[v for v,n in fs];ma=[v for v,c in ms];counter=collections.Counter();sites=[]; targets=collections.Counter(); unproven=[]
for start,end,obj in cr:
 for va in range(start,end-4,4):
  off=s[4]+va-s[3];w=struct.unpack_from('<I',b,off)[0]
  if w!=0xd5033bbf:continue
  k=bisect.bisect_right(ma,va)-1
  if k>=0 and not ms[k][1]:continue
  st=struct.unpack_from('<I',b,off+4)[0]
  if not m.is_host_ctx_flag_strb(st):continue
  f=fs[bisect.bisect_right(fa,va)-1][1];field=(st>>10)&4095;counter[hex(field)]+=1
  sites.append((va,off,obj,f,field,st))
  # Strict contiguous helper -> mov x6,x16 -> restore x16/LR -> flag pairs.
  found=False
  for distance in (8,16,24,32,40,48,56):
   moff=off-distance
   if struct.unpack_from('<I',b,moff)[0]!=0xaa1003e6:continue
   if struct.unpack_from('<I',b,moff+4)[0]!=0xa8c17bf0:continue
   call=struct.unpack_from('<I',b,moff-4)[0]
   if call&0xfc000000!=0x94000000:continue
   if any(struct.unpack_from('<I',b,q)[0]!=0xd5033bbf or not m.is_host_ctx_flag_strb(struct.unpack_from('<I',b,q+4)[0]) for q in range(moff+8,off,8)):continue
   imm=call&0x3ffffff;imm=imm-(1<<26) if imm&(1<<25) else imm
   target=va-distance-4+imm*4;targets[hex(target)]+=1;found=True;break
  if not found:unproven.append(hex(va))
assert len(sites)==64910,len(sites)
# Check the only out-of-line branch destination is an ADRP/ADD/BR veneer to helper.
ven=0x7eecf38;vo=s[4]+ven-s[3];w1,w2,w3=struct.unpack_from('<III',b,vo)
assert w1&0x9f00001f==0x90000010 and w2&0xffc003ff==0x91000210 and w3==0xd61f0200
imm=((w1>>29)&3)|(((w1>>5)&0x7ffff)<<2);imm=imm-(1<<21) if imm&(1<<20) else imm
resolved=(ven&~4095)+(imm<<12)+((w2>>10)&4095)
assert resolved==0xa4900c8,hex(resolved)
assert set(targets)=={'0x7eecf38','0xa4900c8'} and not unproven
with gzip.open(O/'flag-sites.tsv.gz','wt') as out:
 out.write('dmb_va\telf_offset\tobject\tfunction\tfield_offset\tstore_opcode\n')
 for va,off,obj,f,field,st in sites:out.write(f'{va:#x}\t{off:#x}\t{obj}\t{f}\t{field:#x}\t{st:#x}\n')
(O/'sites-summary.json').write_text(json.dumps({'count':len(sites),'fields':dict(counter),'objects':len(set(x[2] for x in sites)),'functions':len(set(x[3] for x in sites)),'elf_sha256':hashlib.sha256(b).hexdigest(),'helper_call_targets':dict(targets),'unproven_pointer_sites':unproven,'first_sites':[hex(x[0]) for x in sites[:4]]},indent=2))
print((O/'sites-summary.json').read_text())
