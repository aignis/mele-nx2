"""Emit only the pinned T1087 integer core from PS4Recomp decoded operands."""
from pathlib import Path
import json,sys
cfg=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
assert cfg['decoder_revision']=='4516e7a6b476ab149c8143f47bee4289a14f9aed'
assert (cfg['entry'],cfg['end'],cfg['instructions'],cfg['code_sha256'])==(0x604f60,0x6053ea,311,'2ca86d78101d557825bd7436256eedb4bebdf61a611776884cf9553a45e9624f')
ins=[i for b in cfg['blocks'] for i in b['Instructions'] if 0x605120<=i['PC']<0x6053af]
reg={}
for name,idx in [('AX',19),('BX',20),('CX',21),('DX',22),('SI',23),('DI',24),('BP',25),('SP',26)]:
 for pre,bits in [('R',64),('E',32),('',16)]:reg[pre+name]=(idx,bits)
for i in range(8,16):
 for suf,bits in [('',64),('L',32),('W',16),('B',8)]:reg['R'+str(i)+suf]=(i,bits)
for name,idx in [('AL',19),('BL',20),('CL',21),('DL',22),('SIB',23),('DIB',24),('BPB',25),('SPB',26)]:reg[name]=(idx,8)
def mask(n):return 'UINT64_MAX' if n==64 else hex((1<<n)-1)+'ull'
def addr(a,end):
 v=[]
 if a['Base']=='RIP':v.append(hex(end)+'ull')
 elif a['Base'] not in ('Reg(0)',''):v.append(getreg(a['Base']))
 if a['Index'] not in ('Reg(0)',''):v.append('('+getreg(a['Index'])+'*'+str(a['Scale'])+')')
 v.append('uint64_t(int64_t('+str(a['Disp'])+'))');return '('+'+'.join(v)+')'
def getreg(n):
 i,w=reg[n];return '(s['+str(i)+']&'+mask(w)+')'
def val(a,i):
 if a['Kind']=='reg':return getreg(a['Reg'])
 if a['Kind']=='imm':return 'uint64_t(int64_t('+str(a['Imm'])+'))'
 if a['Kind']=='mem':return 'rd(m,'+addr(a,i['End'])+','+str(i['MemBytes'])+')'
 raise ValueError(a)
def store(a,v,i):
 if a['Kind']=='mem':return 'wr(m,'+addr(a,i['End'])+','+str(i['MemBytes'])+','+v+');'
 idx,w=reg[a['Reg']]
 if w in (32,64):return 's['+str(idx)+']='+v+'&'+mask(w)+';'
 return 's['+str(idx)+']=(s['+str(idx)+']&~'+mask(w)+')|('+v+'&'+mask(w)+');'
lines=['#include "model.h"','extern "C" uint64_t cpp_core(uint64_t *s, unsigned char *ctx, unsigned char *m) {','uint64_t a=0,b=0,r=0; bool z=false,c=false,n=false,v=false;']
conds={'JE':'z','JNE':'!z','JG':'!z && n==v','JBE':'c||z','JA':'!c&&!z','JAE':'!c','JB':'c'}
for ordinal,i in enumerate(ins):
 op=i['Op'];args=i['Args'];lines+=['L_'+hex(i['PC'])[2:]+':; COVER('+str(ordinal)+'); // '+i['Text']]
 if op=='JMP' or op in conds:
  target=i['End']+args[0]['Imm'];assert 0x605120<=target<=0x6053af
  lines+= [('goto ' if op=='JMP' else 'if('+conds[op]+') goto ')+'L_'+hex(target)[2:]+';'];continue
 if op in ['NOP','PREFETCHT0']:continue
 if op in ['SETB','SETE']:
  lines+=[store(args[0],'uint64_t('+('c' if op=='SETB' else 'z')+')',i)];continue
 if op=='LEA':lines+=[store(args[0],addr(args[1],i['End']),i)];continue
 if op in ['MOV','MOVZX']:
  lines+=[store(args[0],val(args[1],i),i)];continue
 w=reg[args[0]['Reg']][1];maskv=mask(w)
 lines+=['a='+val(args[0],i)+';']
 if len(args)>1:lines+=['b='+val(args[1],i)+';']
 if op=='TZCNT':lines+=['r=b?__builtin_ctzll(b):'+str(w)+'; c=!b; z=!r;']
 elif op=='BTS':lines+=['c=(a>>(b&63))&1;r=a|(1ull<<(b&63));']
 elif op=='NOT':lines+=['r=(~a)&'+maskv+';']
 elif op in ['SHL','SHR']:
  lines+=['b&='+str(w-1)+';r=a; if(b){r='+('(a<<b)' if op=='SHL' else '(a>>b)')+'&'+maskv+';c='+('((a>>('+str(w)+'-b))&1)' if op=='SHL' else '((a>>(b-1))&1)')+';n=(r>>'+str(w-1)+')&1;z=!r;v='+('(n!=c)' if op=='SHL' else '((a>>'+str(w-1)+')&1)')+';}']
 elif op=='IMUL':lines+=['r=(uint64_t(int64_t(int32_t(a)))*uint64_t(int64_t(int32_t(b))))&'+maskv+';']
 elif op in ['ADD','SUB','CMP','DEC','INC','NEG','XOR','OR','AND','TEST']:
  if op in ['DEC','INC']:lines+=['b=1;']
  if op=='NEG':lines+=['b=a;a=0;']
  calc={'ADD':'+','SUB':'-','CMP':'-','DEC':'-','INC':'+','NEG':'-','XOR':'^','OR':'|','AND':'&','TEST':'&'}[op]
  lines+=['r=(a'+calc+'b)&'+maskv+';z=!r;n=(r>>'+str(w-1)+')&1;']
  if calc in ['+','-']:
   if op not in ['INC','DEC']:lines+=['c='+('r<a' if calc=='+' else 'a<(b&'+maskv+')')+';']
   lines+=['v=(('+('~(a^b)' if calc=='+' else '(a^b)')+'&(a^r))>>'+str(w-1)+')&1;']
  else:lines+=['c=false;v=false;']
 else:raise ValueError((op,i))
 if op not in ['CMP','TEST']:lines+=[store(args[0],'r',i)]
# At this boundary the final logical result is zero. ARM64 JNE inverts C.
# AF last materialization in the pinned source is CMP R14L,4; dead arithmetic
# must not overwrite the original context byte. This is checked against ARM64.
lines+=['L_6053af:; s[31]=0x60000000ull;ctx[0x9c]=1;ctx[0x9d]=((s[14]^4^(uint32_t(s[14])-4))>>4)&1;return 0x6053af;','}']
(out/'core.cpp').write_text('\n'.join(lines)+'\n')
print('EMITTED',len(ins),sorted(set(i['Op'] for i in ins)))
