"""Verify B1 machine code is actually linked into the exact70 ELF (mask relocations only)."""
from pathlib import Path
import struct,json,hashlib
from build import sections
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t796'
elf=Path(json.loads((OUT/'helper70.json').read_text())['elf']);raw=elf.read_bytes();secs=sections(elf)
def symbols(s):
 st=s['.strtab'];res={}
 for off in range(0,len(s['.symtab']),24):
  name,info,other,idx,value,size=struct.unpack_from('<IBBHQQ',s['.symtab'],off)
  if idx and name:res[st[name:st.find(b'\0',name)].decode()]=value
 return res
es=symbols(secs);h_off=struct.unpack_from('<Q',raw,40)[0];h_size,h_count,h_names=struct.unpack_from('<HHH',raw,58);hs=[struct.unpack_from('<IIQQQQIIQQ',raw,h_off+i*h_size) for i in range(h_count)];names=raw[hs[h_names][4]:hs[h_names][4]+hs[h_names][5]]
text_addr=next(h[3] for h in hs if names[h[0]:].split(b'\0')[0]==b'.text');del raw
results=[]
for p in sorted(Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects').glob('code_*.o')):
 s=sections(p);sy=symbols(s);name=next(k for k in sy if k.startswith('_fn_'));base=es[name]-sy[name]-text_addr
 original=bytearray(s['.text']);linked=bytearray(secs['.text'][base:base+len(original)])
 assert len(original)==len(linked)
 for i in range(0,len(s.get('.rela.text',b'')),24):
  off,info,add=struct.unpack_from('<QQq',s['.rela.text'],i);assert info&0xffffffff in (275,277,278,282,283,284,285,286,299),hex(info&0xffffffff)
  original[off:off+4]=linked[off:off+4]=b'\0'*4
 assert original==linked,p.name+' is not exact70 linked code'
 reads=[]
 for offset,(ins,) in enumerate(struct.iter_unpack('<I',s['.text'])):
  if (ins&0x3b400000)==0x39400000:
   width=1<<(ins>>30);imm=((ins>>10)&4095)*width
   if imm<=156<imm+width:reads.append({'offset':offset*4,'base':(ins>>5)&31,'word':hex(ins),'width':width})
 results.append({'pf_offset_loads':reads,'object':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'linked_address':hex(base+text_addr),'text_bytes':len(original),'match':True})
(OUT/'linked70.json').write_text(json.dumps(results,indent=2));print('exact70 linked code PASS',len(results))
