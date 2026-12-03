"""Recover dc9f7a45 and adapt one complete F4 leaf; never alter corpus inputs."""
from pathlib import Path
import argparse,subprocess,re,json,hashlib,sys
D=Path(__file__).resolve().parent
def write(path,text):path.write_text(text,newline='\n')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def generate(O,source):
 raw=source.read_text(); assert sha(source)=='2b0208d93620e769e6bb9701462592882101d8720ea3fc0431f6a1988032a0bd'
 start=raw.index('_fn_0x1c49380:');end=raw.find('\n.globl ',start);body=raw[start:end if end>=0 else None]
 pcs=[dict(PC=int(p,16),Text=t) for p,t in re.findall(r'// (0x[0-9a-f]+): (.*)',body)]; assert len(pcs)==317
 write(O/'original.s',body);write(O/'pcs.json',json.dumps(pcs))
 return body,pcs

def adapt(O):
 sys.path.insert(0,str(D/'t1190'));from region import segments,flag_contract,require,Rejected
 rows=json.loads((O/'instructions.json').read_text());raw=(O/'original.s').read_text();ss=segments(raw,rows[0]['PC'],rows[-1]['End'])
 assert set(ss)=={i['PC'] for i in rows}
 header=(D/'historical/pkg/runtime/core/recomp_context.h').read_text();helpers=header[header.index('static inline uint8_t compute_parity'):header.index('// 16-bit flag setters')].replace('GuestContext','Flags')
 code=['#include <stdint.h>','#include <string.h>','struct Flags { uint8_t cf,zf,sf,of; };',helpers,'extern "C" uint64_t t2548_core(uint64_t*s,unsigned char*ctx,unsigned char*m){','Flags f{uint8_t((s[31]>>29)&1),uint8_t((s[31]>>30)&1),uint8_t((s[31]>>31)&1),uint8_t((s[31]>>28)&1)};','uint8_t pf=ctx[0x9c],af=ctx[0x9d],raw_c=f.cf;']
 regs={'rax':19,'rbx':20,'rcx':21,'rdx':22,'rsi':23,'rdi':24,'rbp':25,'rsp':26,**{'r'+str(i):i for i in range(8,16)}}
 contracts=[]
 for ordinal,i in enumerate(rows):
  p=i['PC'];op=i['Op'];source=ss[p][1];source=re.split(r'\n\s*\.globl ',source)[0]
  require(op in {'LEA','CMP','JE','XOR','SETE','SHL','DEC','RET','MOV'},'unreviewed pilot opcode '+op)
  # The source hash pins the reviewed immediate shift sequence; other lowering
  # contracts are recovered by the existing T1190 analyzer, never guessed.
  if op=='SHL':
   require(i['Text']=='SHL EAX, 0x6' and 'lsl x0, x4, #6' in source and 'rmif x2, #0, #3' in source,'unproved immediate shift')
   f=dict(kind='shift-immediate',pf=False,af=False,carry_flip=False)
  else:
   i['Args']=[];f=flag_contract(i,source,False)
  contracts.append(dict(PC=p,flags=f))
  code+=['loc_'+hex(p)+':;','COVER('+str(ordinal)+');']
  if op=='RET':
   if f['carry_flip']:code.append('raw_c=!raw_c;')
   code+=['memcpy(s+16,m+s[26],8);s[26]+=8;','s[31]=(uint64_t(f.sf)<<31)|(uint64_t(f.zf)<<30)|(uint64_t(raw_c)<<29)|(uint64_t(f.of)<<28);','ctx[0x9c]=pf;ctx[0x9d]=af;return s[16];'];continue
  lines='\n'.join(i['Lines']).replace('RECOMP_POP_UNWIND();','')
  for name,k in regs.items():lines=re.sub(r'ctx->'+name+r'\b','s['+str(k)+']',lines)
  lines=re.sub(r'ctx->(cf|sf|of|zf)',r'f.\1',lines)
  lines=lines.replace('(ctx,','(&f,')
  # Add the PF/AF materializations present in F4 only. Historical helpers lack
  # these fields. Keep them local until the ABI boundary.
  extra=[]
  if f['pf']:extra+=['pf=compute_parity(uint8_t(res));']
  if f['af']:extra+=['af=uint8_t(((a^'+('1' if op=='DEC' else 'b')+'^res)>>4)&1);']
  if op=='CMP':extra+=['raw_c=!f.cf;']
  if op=='XOR':extra+=['raw_c=0;']
  if op=='SHL':extra+=['raw_c=(uint64_t(a)<<6)>>32&1;f.of=((uint64_t(a)<<6)^(uint64_t(a)<<5))>>31&1;']
  if extra:
   at=lines.rfind('    }');require(at>=0,'missing arithmetic scope');lines=lines[:at]+'\n'.join(extra)+'\n'+lines[at:]
  require('ctx' not in lines and not re.search(r'\b(?:abort|recomp_dispatch|fn_0x)\b',lines),'unsupported emitted dependency')
  code.append(lines)
  if f['carry_flip']:code.append('raw_c=!raw_c;')
 code.append('}')
 result='\n'.join(code)+'\n';result=result.replace('#include <string.h>','#include <string.h>\n#ifdef T2548_COVERAGE\nextern uint64_t coverage[317];\n#define COVER(i) (++coverage[i])\n#else\n#define COVER(i) ((void)0)\n#endif')
 write(O/'core.cpp',result);write(O/'contracts.json',json.dumps(contracts,indent=2))
 # Reuse the full-save T1190 ABI adapter and selector gate, with independent symbols.
 adapter=(D/'t1190/lift_cpp_decode_adapter.S').read_text().replace('lift_cpp_decode_guest_entry','t2548_guest_entry').replace('lift_cpp_decode_604110','t2548_core')
 write(O/'adapter.S',adapter)
 gate="""stp x17,x30,[sp,#-16]!
adrp x17,t2548_enabled
ldr w17,[x17,:lo12:t2548_enabled]
cbz w17,original_path
ldr x17,[sp]
bl t2548_guest_entry
ldr x30,[sp,#8]
add sp,sp,#16
ret
original_path:
ldp x17,x30,[sp],#16
"""
 write(O/'candidate.s','_fn_0x1c49380_candidate:\n'+gate+raw.replace('_fn_0x1c49380:','_fn_0x1c49380_original:').replace('L_fn_0x1c49380','L_original'))
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);generate(a.out,a.source)
