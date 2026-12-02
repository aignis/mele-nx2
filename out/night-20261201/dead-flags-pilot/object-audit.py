from pathlib import Path
import struct,json,subprocess,re,collections,hashlib
O=Path(__file__).resolve().parent;B=O.parents[1];old=B/'barriers133/stack/objects/code_008.o';new=O/'code_008.o'
def elf(path):
 data=path.read_bytes();shoff=struct.unpack_from('<Q',data,40)[0];ss,n,st=struct.unpack_from('<HHH',data,58);hdr=lambda i:struct.unpack_from('<IIQQQQIIQQ',data,shoff+i*ss);strings=hdr(st);ns=data[strings[4]:strings[4]+strings[5]];sections={ns[hdr(i)[0]:].split(b'\0')[0].decode():hdr(i) for i in range(n)}
 sym=sections['.symtab'];strh=hdr(sym[6]);names=data[strh[4]:strh[4]+strh[5]];symbols={}
 for off in range(sym[4],sym[4]+sym[5],sym[9]):
  no,info,other,sh,value,size=struct.unpack_from('<IBBHQQ',data,off);name=names[no:].split(b'\0')[0].decode()
  if name.startswith('_fn_') and sh!=0:symbols[name]=(value,size)
 text=sections['.text'];raw=data[text[4]:text[4]+text[5]]
 return data,sections,symbols,raw
od,os,of,ot=elf(old);nd,ns,nf,nt=elf(new);assert set(of)==set(nf) and len(of)==17
rows=[];ordered=sorted(of,key=lambda x:of[x][0])
for j,name in enumerate(ordered):
 oa=of[name][0];ob=of[ordered[j+1]][0] if j+1<len(ordered) else len(ot);na=nf[name][0];nb=nf[ordered[j+1]][0] if j+1<len(ordered) else len(nt)
 if name!='_fn_0x7b330':assert ot[oa:ob]==nt[na:nb],name
 rows.append({'function':name,'unchanged':name!='_fn_0x7b330','old_offset':oa,'new_offset':na,'old_bytes':ob-oa,'new_bytes':nb-na})
assert len(ot)-len(nt)==112
# Relocations outside the replaced function retain their target, type and offset
# within their owner; the changed function's target inventory remains identical.
def relocs(data,sections,functions):
 hdr=lambda i:struct.unpack_from('<IIQQQQIIQQ',data,struct.unpack_from('<Q',data,40)[0]+i*struct.unpack_from('<H',data,58)[0]);sym=sections['.symtab'];s=hdr(sym[6]);names=data[s[4]:s[4]+s[5]];symbols=[]
 for off in range(sym[4],sym[4]+sym[5],sym[9]):
  no,info,other,sh,val,size=struct.unpack_from('<IBBHQQ',data,off);symbols.append(names[no:].split(b'\0')[0].decode())
 out=collections.defaultdict(list);order=sorted(functions,key=lambda x:functions[x][0])
 for sec,h in sections.items():
  if h[1]!=4:continue
  for pos in range(h[4],h[4]+h[5],h[9]):
   off,info,addend=struct.unpack_from('<QQq',data,pos);name=symbols[info>>32];owner=next((x for x in reversed(order) if functions[x][0]<=off),'<header>');base=functions[owner][0] if owner in functions else 0;out[owner].append((off-base,info&0xffffffff,name,addend))
 return out
orr=relocs(od,os,of);nrr=relocs(nd,ns,nf)
for name in ordered:
 if name!='_fn_0x7b330':assert orr[name]==nrr[name],('relocations',name)
 else:assert collections.Counter(x[1:] for x in orr[name])==collections.Counter(x[1:] for x in nrr[name]),'changed function relocation targets'
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
def decode(path):
 text=subprocess.check_output([objdump,'-d',str(path)],text=True);counts=collections.Counter();bad=[]
 for line in text.splitlines():
  m=re.match(r'\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+(\S+)',line)
  if m:counts[m[1]]+=1
  if re.search(r'\b(?:cntd|ptrue|whilelo|smstart|smstop)\b|\bz\d+\.[bhsd]\b|\bp\d+\.[bhsd]\b',line):bad.append(line)
 assert not bad,bad
 return counts
a=decode(old);b=decode(new);delta={k:b[k]-a[k] for k in a.keys()|b.keys() if a[k]!=b[k]};assert delta=={'add':14,'adds':-14,'cset':-14,'rmif':-14},delta
assert a['dmb']==b['dmb'] and a['nop']==b['nop']
result={'status':'PASS_INCREMENTAL_STATIC','object_sha256':hashlib.sha256(nd).hexdigest(),'parent_sha256':hashlib.sha256(od).hexdigest(),'text_delta_bytes':-112,'functions':rows,'other_16_functions_byte_exact':True,'relocations_other_functions_exact':True,'relocation_targets_types_addends_changed_function_preserved':True,'instruction_delta':delta,'DMB_NOP_counts_preserved':True,'CFI_sections':{s:ns[s][5] for s in ns if 'frame' in s},'ISA_scope':'All decoded words of changed object; exact mnemonic multiset delta only ADD for CSET/ADDS/RMIF; no new ISA family; inherited corpus not reaudited'}
(O/'object-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],delta)
