import struct,json,pathlib,hashlib
r=pathlib.Path(__file__).parent;b=json.loads((r/'binding.json').read_text())
def elf(path):
 d=pathlib.Path(path).read_bytes();assert d[:6]==b'\x7fELF\x02\x01';off=struct.unpack_from('<Q',d,40)[0];size,n=struct.unpack_from('<HH',d,58);sections=[struct.unpack_from('<IIQQQQIIQQ',d,off+i*size) for i in range(n)];symbols={};relocs={}
 for sec in sections:
  if sec[1]==2:
   strings=sections[sec[6]];st=d[strings[4]:strings[4]+strings[5]]
   for pos in range(sec[4],sec[4]+sec[5],sec[9]):
    name,info,other,idx,value,length=struct.unpack_from('<IBBHQQ',d,pos);name=st[name:st.find(b'\0',name)].decode()
    if name and idx<len(sections) and idx and length:
     target=sections[idx];start=target[4]+value-target[3];symbols[name]=(idx,value,d[start:start+length])
  if sec[1]==4:
   for pos in range(sec[4],sec[4]+sec[5],sec[9]):
    offset=struct.unpack_from('<Q',d,pos)[0];relocs.setdefault(sec[7],[]).append(offset)
 return symbols,relocs
obj,rel=elf(b['object']['path']);final,_=elf(b['elf']);results=[]
for name in ['sema_wait_core','me1_sema_signal_n','me1_sema_create_ex','me1_sema_cancel','me1_sema_delete']:
 idx,value,data=obj[name];_,address,linked=final[name];mask=set()
 for offset in rel.get(idx,[]):
  if value<=offset<value+len(data):mask.update(range(offset-value, min(offset-value+4,len(data))))
 same=len(data)==len(linked) and all(a==bb for i,(a,bb) in enumerate(zip(data,linked)) if i not in mask)
 results.append({'symbol':name,'final_address':hex(address),'bytes':len(data),'masked_relocation_bytes':len(mask),'nonrelocated_bytes_equal':same});assert same
(r/'instruction-binding.json').write_text(json.dumps({'method':'ELF64 section/symbol bytes; each AArch64 relocation instruction masked as four bytes; relocation encodings not independently verified','results':results,'scope':'Binds unchanged instruction bytes from hash-verified object to final functions; does not establish compile provenance'},indent=2));print('5 object/final instruction bindings PASS (relocation bytes excluded)')
