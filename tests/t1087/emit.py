"""Emit an explicitly audited single-entry/single-exit PS4Recomp region.
The historical positional CLI keeps its pinned region, but never its former
constant NZCV/PF/AF outputs. See analysis.json for the effective flag contract.
"""
from pathlib import Path
import argparse,json,re
from region import REG,Rejected,analyze,require
DEFAULT_SOURCE=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s')
DEFAULT_DISPATCH=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c')
def mask(n):return 'UINT64_MAX' if n==64 else hex((1<<n)-1)+'ull'
def emit(analysis,function='cpp_core',ordered=True):
 require(re.fullmatch(r'[A-Za-z_]\w*',function),'invalid exported function')
 def getreg(name):
  x,w=REG[name];return '(s['+str(x)+']&'+mask(w)+')'
 def addr(a,end):
  v=[]
  if a['Base']=='RIP':v.append(hex(end)+'ull')
  elif a['Base'] not in ['','Reg(0)']:v.append(getreg(a['Base']))
  if a['Index'] not in ['','Reg(0)']:v.append('('+getreg(a['Index'])+'*'+str(a['Scale'])+')')
  v.append('uint64_t(int64_t('+str(a['Disp'])+'))');return '('+'+'.join(v)+')'
 plans={x['instruction']['PC']:x for x in analysis['instructions']}
 def val(a,i):
  if a['Kind']=='reg':return getreg(a['Reg'])
  if a['Kind']=='imm':return 'uint64_t(int64_t('+str(a['Imm'])+'))'
  if a['Kind']=='mem':
   require(i['MemBytes'] in [1,2,4,8],'unsupported read width')
   name='rd_site<'+hex(i['PC'])+'>' if ordered and plans[i['PC']]['memory_ordered_eligible'] else 'rd'
   return name+'(m,'+addr(a,i['End'])+','+str(i['MemBytes'])+')'
  raise Rejected('unsupported value operand')
 def store(a,v,i):
  if a['Kind']=='mem':
   require(i['MemBytes'] in [2,4],'store width needs separate validation')
   name='wr_site<'+hex(i['PC'])+'>' if ordered and plans[i['PC']]['memory_ordered_eligible'] else 'wr'
   return name+'(m,'+addr(a,i['End'])+','+str(i['MemBytes'])+','+v+');'
  require(a['Kind']=='reg','unsupported destination')
  x,w=REG[a['Reg']]
  if w in [32,64]:return 's['+str(x)+']=('+v+')&'+mask(w)+';'
  return 's['+str(x)+']=(s['+str(x)+']&~'+mask(w)+')|(('+v+')&'+mask(w)+');'
 cond={'eq':'z','ne':'!z','cs':'c','hs':'c','cc':'!c','lo':'!c','mi':'n','pl':'!n','vs':'v','vc':'!v','hi':'c&&!z','ls':'!c||z','ge':'n==v','lt':'n!=v','gt':'!z&&n==v','le':'z||n!=v'}
 lines=['#include "'+('lift_cpp_core_model.h' if ordered else 'model.h')+'"']
 if ordered:lines.append('#include "lift_cpp_ordered_access.h"')
 lines+=['extern "C" uint64_t '+function+'(uint64_t*s,unsigned char*ctx,unsigned char*m){','(void)ctx;(void)m; uint64_t a=0,b=0,r=0,wide=0,diff=0;bool saved_c=false;','(void)a;(void)b;(void)r;(void)wide;(void)diff;(void)saved_c;','bool n=(s[31]>>31)&1,z=(s[31]>>30)&1,c=(s[31]>>29)&1,v=(s[31]>>28)&1;']
 def parity(f):
  if f['pf']:lines.append('ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));')
  if f['af']:lines.append('ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);')
 for ordinal,item in enumerate(analysis['instructions']):
  i=item['instruction'];f=item['flags'];op=i['Op'];args=i['Args'];kind=f['kind']
  lines.append('L_'+format(i['PC'],'x')+':; COVER('+str(ordinal)+'); // '+i['Text'])
  if op.startswith('J'):
   if f['carry_flip']:lines.append('c=!c;')
   target=i['End']+args[0]['Imm'];lines.append(('goto ' if op=='JMP' else 'if('+cond[f['branch_condition']]+')goto ')+'L_'+format(target,'x')+';');continue
  if op in ['NOP','PREFETCHT0']:pass
  elif op in ['SETB','SETE']:
   require(f['set_condition'] in cond,'unknown SET condition');lines.append(store(args[0],'uint64_t('+cond[f['set_condition']]+')',i))
  elif op=='LEA':lines.append(store(args[0],addr(args[1],i['End']),i))
  elif op in ['MOV','MOVZX']:lines.append(store(args[0],val(args[1],i),i))
  else:
   require(args and args[0]['Kind']=='reg','arithmetic memory destination is not supported')
   width=REG[args[0]['Reg']][1];require(width in [32,64],'arithmetic sub-width requires another lowering proof');m=mask(width)
   lines.append('a='+val(args[0],i)+';')
   if len(args)>1:lines.append('b='+val(args[1],i)+';')
   if op=='TZCNT':lines.append('r=b?__builtin_ctzll(b):'+str(width)+';')
   elif op=='BTS':
    lines.append('b&='+str(width-1)+';r=a|(1ull<<b);')
    if kind=='bit':lines.append('c=(a>>b)&1;')
   elif op=='NOT':lines.append('r=(~a)&'+m+';')
   elif op in ['SHL','SHR']:
    lines.append('b&='+str(width-1)+';r='+('(a<<b)' if op=='SHL' else '(a>>b)')+'&'+m+';')
    if kind=='shift':
     lines.append('if(b){')
     cf='((a>>('+str(width)+'-b))&1)' if op=='SHL' else '((a>>(b-1))&1)'
     lines.append('saved_c='+cf+';n=(r>>'+str(width-1)+')&1;z=!r;v='+('(n!=saved_c)' if op=='SHL' else '((a>>'+str(width-1)+')&1)')+';c='+('!saved_c' if f['shift_carry_inverted'] else 'saved_c')+';')
     parity(f);lines.append('}')
   elif op=='IMUL':
    require(width==32,'only proven 32-bit signed IMUL is supported')
    lines.append('wide=uint64_t(int64_t(int32_t(a))*int64_t(int32_t(b)));r=wide&0xffffffffull;')
    if kind=='imul32':lines.append('diff=wide-uint64_t(int64_t(int32_t(r)));n=(diff>>63)&1;z=!diff;c=v=(wide!=uint64_t(int64_t(int32_t(r))));')
   elif op in ['ADD','SUB','CMP','DEC','INC','NEG','XOR','OR','AND','TEST']:
    if op in ['DEC','INC']:lines.append('b=1;saved_c=c;')
    if op=='NEG':lines.append('b=a;a=0;')
    sign={'ADD':'+','SUB':'-','CMP':'-','DEC':'-','INC':'+','NEG':'-','XOR':'^','OR':'|','AND':'&','TEST':'&'}[op]
    lines.append('r=(a'+sign+'b)&'+m+';')
    if kind in ['add','sub','inc','dec','logical']:
     lines.append('n=(r>>'+str(width-1)+')&1;z=!r;')
     if kind=='logical':lines.append('c=false;v=false;')
     else:
      lines.append('c='+('saved_c' if kind in ['inc','dec'] else 'r<a' if kind=='add' else 'a>=(b&'+m+')')+';')
      lines.append('v=(('+('~(a^b)' if sign=='+' else '(a^b)')+'&(a^r))>>'+str(width-1)+')&1;')
     parity(f)
   else:raise Rejected('unimplemented opcode '+op)
   if op not in ['CMP','TEST']:lines.append(store(args[0],'r',i))
  if f['carry_flip']:lines.append('c=!c;')
 for exit in analysis['exits']:
  lines+=['L_'+format(exit,'x')+':;','s[31]=(uint64_t(n)<<31)|(uint64_t(z)<<30)|(uint64_t(c)<<29)|(uint64_t(v)<<28);','return '+hex(exit)+';']
 lines.append('}');return '\n'.join(lines)+'\n'

def main():
 p=argparse.ArgumentParser();p.add_argument('cfg',type=Path);p.add_argument('out',type=Path);p.add_argument('--spec',type=Path,default=Path(__file__).parents[1]/'t1174/regions/core_605120.json');p.add_argument('--source',type=Path,default=DEFAULT_SOURCE);p.add_argument('--dispatch',type=Path,default=DEFAULT_DISPATCH);p.add_argument('--function',default='cpp_core');p.add_argument('--ordered',action='store_true',default=True);a=p.parse_args()
 cfg=json.loads(a.cfg.read_text());spec=json.loads(a.spec.read_text());plan=analyze(cfg,spec,a.source,a.dispatch)
 code=emit(plan,a.function,a.ordered);a.out.mkdir(parents=True,exist_ok=True);(a.out/'core.cpp').write_text(code);(a.out/'analysis.json').write_text(json.dumps(plan,indent=2)+'\n');print('EMITTED',len(plan['instructions']),'entry',hex(plan['entry']),'exit',list(map(hex,plan['exits'])),'live flags',plan['flag_live_out'])
if __name__=='__main__':main()
