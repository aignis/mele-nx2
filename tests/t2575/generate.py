"""T2575/T2572: bounded call lowering over exact F4 instruction contracts."""
from pathlib import Path
import sys,re,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'t2548/t1190'))
from region import flag_contract,segments,require,Rejected
REG={'rax':19,'rbx':20,'rcx':21,'rdx':22,'rsi':23,'rdi':24,'rbp':25,'rsp':26,'rip':16,**{'r'+str(i):i for i in range(8,16)}}
PACK='s[31]=(uint64_t(f.sf)<<31)|(uint64_t(f.zf)<<30)|(uint64_t(raw_c)<<29)|(uint64_t(f.of)<<28);ctx[0x9c]=pf;ctx[0x9d]=af;'
LOAD='f={uint8_t((s[31]>>29)&1),uint8_t((s[31]>>30)&1),uint8_t((s[31]>>31)&1),uint8_t((s[31]>>28)&1)};raw_c=f.cf;pf=ctx[0x9c];af=ctx[0x9d];'
def rewrite(s):
 for name,k in REG.items():s=re.sub(r'ctx->'+name+r'\b',f's[{k}]',s)
 s=re.sub(r'ctx->(cf|sf|of|zf)',r'f.\1',s);s=re.sub(r'(set_flags_\w+)\(ctx,',r'\1(&f,',s)
 return s

def emit_function(rows,raw,entry,known,guard=None):
 ss=segments(raw,rows[0]['PC'],rows[-1]['End']);contracts=[]
 code=[f'extern "C" uint64_t c_{entry:x}(uint64_t*s,unsigned char*ctx,unsigned char*m){{']
 if guard:code+=[guard]
 code+=['Flags f;uint8_t pf,af,raw_c;'+LOAD]
 for n,i in enumerate(rows):
  p=i['PC'];op=i['Op'];source=re.split(r'\n\s*\.globl ',ss[p][1])[0]
  require(op in {'PUSH','POP','MOV','TEST','CMP','ADD','JNE','JE','JMP','RET','XOR','CALL'},'unsupported opcode '+op)
  code += ['loc_'+hex(p)+':;','COVER('+str(n+(64 if entry==0xe90700 else 0))+');']
  if op=='CALL':
   require(not re.search(r'\b(?:cfinv|msr|adds|subs|ands|cmp)\b',source),'CALL changes physical flags')
   lines=rewrite('\n'.join(i['Lines']));require('uint64_t call_target' in lines,'CALL target not captured')
   # Historical C uses one explicit target and one guest push. Synchronize physical
   # flags and auxiliary bytes before either a direct C call or ARM dispatch.
   lines=lines.replace('    ctx->rip = call_target;', '    s[16] = call_target;')
   lines=lines.replace('    s[16] = call_target;', '    s[16] = call_target;'+PACK)
   lines=re.sub(r'fn_0x([0-9a-f]+)\(ctx\);',lambda m:f'c_{m[1]}(s,ctx,m);',lines)
   lines=lines.replace('recomp_dispatch(ctx, call_target);','t2575_dispatch(s,ctx,m,call_target);')
   # Validate guest return address before resuming the C caller. An unusual
   # nonlocal return is rejected; it is outside this bounded D2b contract.
   pos=lines.rfind('    }');lines=lines[:pos]+f'if(s[16]!=0x{i["End"]:x}ULL)__builtin_trap();'+LOAD+lines[pos:]
   require('ctx->' not in lines,'unsupported CALL dependency');code+=[lines];continue
  f=flag_contract(dict(i,Args=[]),source,False);contracts.append(dict(PC=p,flags=f))
  if op=='RET':
   code += ['raw_c=!raw_c;' if f['carry_flip'] else '', 'memcpy(s+16,m+s[26],8);s[26]+=8;',PACK,'return s[16];'];continue
  lines=rewrite('\n'.join(i['Lines']).replace('RECOMP_POP_UNWIND();',''))
  extra=[]
  if f['pf']:extra+=['pf=compute_parity(uint8_t(res));']
  if f['af']:extra+=['af=uint8_t(((a^b^res)>>4)&1);']
  if f['kind'] in ['add','sub','logical']:
   extra+=['raw_c='+('!f.cf' if f['kind']=='sub' else 'f.cf')+';']
  if extra:
   at=lines.rfind('    }');require(at>=0,'missing arithmetic scope');lines=lines[:at]+'\n'.join(extra)+'\n'+lines[at:]
  require('ctx->' not in lines and not re.search(r'\b(?:abort|recomp_dispatch|fn_0x)\b',lines),'unsupported dependency')
  if f['carry_flip'] and op.startswith('J'):code+=['raw_c=!raw_c;']
  code += [lines]
  if f['carry_flip'] and not op.startswith('J'):code+=['raw_c=!raw_c;']
 code += ['}'];return '\n'.join(code),contracts

def generate(O):
 header=(D.parent/'t2548/historical/pkg/runtime/core/recomp_context.h').read_text();helpers=header[header.index('static inline uint8_t compute_parity'):header.index('// Function pointer type')].replace('GuestContext','Flags')
 pre=['#include <stdint.h>','#include <string.h>','struct Flags{uint8_t cf,zf,sf,of;};',helpers,
 'extern "C" uint64_t t2575_dispatch(uint64_t*,unsigned char*,unsigned char*,uint64_t);',
 'extern "C" uint64_t t2575_fallback(uint64_t*,unsigned char*,unsigned char*,uint64_t);',
 'extern "C" uint64_t c_e90700(uint64_t*,unsigned char*,unsigned char*);']
 for bits in [8,16,32,64]:pre += [f'#define MEM_U{bits}(a) (*(uint{bits}_t*)(m+uint64_t(a)))']
 pre+=['#ifdef T2575_COVERAGE','extern uint64_t coverage[128];','#define COVER(i) (++coverage[i])','#else','#define COVER(i) ((void)0)','#endif']
 contracts=[]
 for entry in [0x1753e10,0xe90700]:
  A=O/hex(entry);rows=json.loads((A/'instructions.json').read_text());raw=(A/'original.s').read_text()
  if entry==0xe90700:
   # D2b does not expand callee trees (D2c). This guarded closed path is the
   # fixture's real callee. All other paths use unchanged F4 before any mutation.
   allowed={0xe90700,0xe90704,0xe90706,0xe90708,0xe9070a,0xe90836,0xe9083a,0xe9083c}
   rows=[i for i in rows if i['PC'] in allowed]
   guard='if(MEM_U32(s[24]+8)==0)return t2575_fallback(s,ctx,m,0xe90700);'
   # JE's unsupported destination is unreachable after the guard. Reject it
   # explicitly rather than emitting any unseen instruction tree.
   for i in rows:
    if i['PC']==0xe90706:i['Lines']=['if(f.zf) __builtin_trap();']
  else:guard=None
  body,c=emit_function(rows,raw,entry,{0xe90700},guard);pre+=[body];contracts+=c
 (O/'core.cpp').write_text('\n'.join(pre)+'\n');(O/'contracts.json').write_text(json.dumps(contracts,indent=2))

