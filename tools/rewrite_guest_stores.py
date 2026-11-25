#!/usr/bin/env python3
# Out-of-line reservations around all emitted non-SP stores in an ABI2 corpus.
from pathlib import Path
import re,json,hashlib,sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.rewrite_rbp_tso import symbolize_numeric_branches
STORE=re.compile(r'^(?P<indent>[ \t]*)(?P<op>st\w+|cas\w*|swp\w*|ld(?:add|clr|eor|set|smax|smin|umax|umin)\w*)[ \t]+(?P<data>[^\n]*?)\[(?P<address>[^]\n]+)\](?P<suffix>[^\n]*)(?P<end>\n|$)',re.M)
SUPPORTED={'str','strb','strh','stlr','stlrb','stlrh','ldaddal','casal','caspal','swpal'}
FRAME=816

def canonical(m):return m['op']+' '+re.sub(r'\s+',' ',m['data'].strip())+' ['+re.sub(r'\s+',' ',m['address'].strip())+']'+m['suffix'].strip()
def width(op,data):
 if op.endswith('b') or op=='strb':return 1
 if op.endswith('h') or op=='strh':return 2
 r=re.match(r'([wxqdsbh])(?:[0-9]+|zr)\b',data.strip());assert r,(op,data)
 n={'w':4,'x':8,'q':16,'d':8,'s':4,'b':1,'h':2}[r[1]]
 return n*2 if op.startswith('casp') else n

def load_saved(target,reg):
 assert re.fullmatch(r'[xw](?:[0-9]|[12][0-9]|30)',reg),reg
 return ' ldr '+target+', [sp, #'+str(int(reg[1:])*8)+']\n'
def address_code(address):
 a=[x.strip() for x in address.split(',')];assert 1<=len(a)<=3,a
 code=load_saved('x0',a[0])
 if len(a)==1:return code
 if a[1].startswith('#'):
  value=int(a[1][1:],0);assert abs(value)<4096 and len(a)==2,a
  return code+(' add' if value>=0 else ' sub')+' x0, x0, #'+str(abs(value))+'\n'
 reg=a[1];code+=load_saved('w1' if reg.startswith('w') else 'x1',reg)
 ext=', '+a[2] if len(a)==3 else ''
 return code+' add x0, x0, '+('w1' if reg.startswith('w') else 'x1')+ext+'\n'
def save():
 s=''.join(' stp x%d, x%d, [sp, #%d]\n'%(i,i+1,i*8) for i in range(0,30,2))+' str x30, [sp, #240]\n'
 s+=''.join(' stp q%d, q%d, [sp, #%d]\n'%(i,i+1,256+i*16) for i in range(0,32,2))
 for reg,off in [('nzcv',768),('fpcr',776),('fpsr',784)]:s+=' mrs x16, '+reg+'\n str x16, [sp, #'+str(off)+']\n'
 return s
def restore():
 s=''
 for reg,off in [('nzcv',768),('fpcr',776),('fpsr',784)]:s+=' ldr x16, [sp, #'+str(off)+']\n msr '+reg+', x16\n'
 s+=''.join(' ldp q%d, q%d, [sp, #%d]\n'%(i,i+1,256+i*16) for i in range(0,32,2))
 return s+''.join(' ldp x%d, x%d, [sp, #%d]\n'%(i,i+1,i*8) for i in range(0,30,2))+' ldr x30, [sp, #240]\n'
def thunk(name,op,data,address,instruction):
 n=width(op,data);ea=address_code(address)
 s='.global '+name+'\n.hidden '+name+'\n.type '+name+', %function\n'+name+':\n'
 s+='''#ifdef LIFT_GUEST_STORE_CPU_ONLY
 /* Explicit no-GPU diagnostic; never a silent real-graphics provider. */
 sub sp, sp, #16
 str x30, [sp]
 ldp x16, x17, [sp, #16]
 ldr x30, [sp, #32]
'''+ ' '+instruction+'\n'+''' stp x16, x17, [sp, #16]
 str x30, [sp, #32]
 ldr x16, [sp]
 add sp, sp, #16
 ret x16
#else
'''
 s+=' sub sp, sp, #816\n'+save()
 s+=''' str x30, [sp, #800]
 ldr x16, [sp, #816]
 ldr x17, [sp, #824]
 stp x16, x17, [sp, #128]
 ldr x16, [sp, #832]
 str x16, [sp, #240]
'''+ea+' mov x1, #'+str(n)+'\n bl lift_guest_store_acquire\n str x0, [sp, #792]\n'+restore()+' '+instruction+'\n'+save()
 s+=' ldr x0, [sp, #792]\n bl lift_guest_store_release\n'+restore()
 s+=''' ldp x16, x17, [sp, #128]
 str x16, [sp, #816]
 str x17, [sp, #824]
 ldr x16, [sp, #240]
 str x16, [sp, #832]
 ldr x16, [sp, #800]
 add sp, sp, #816
 ret x16
#endif
.size '''+name+', .-'+name+'\n'
 return s

def rewrite(text,forms):
 text=symbolize_numeric_branches(text);sites=[];previous=0;parts=[]
 for m in STORE.finditer(text):
  if m['address'].strip().split(',')[0]=='sp':continue
  assert m['op'] in SUPPORTED,('unsupported writer',m[0])
  assert not m['suffix'].strip(),('writeback/suffix needs explicit support',m[0])
  instruction=canonical(m);symbol='_lift_guest_store_'+hashlib.sha256(instruction.encode()).hexdigest()[:16]
  if symbol not in forms:forms[symbol]=(m['op'],m['data'],m['address'],instruction)
  else:assert forms[symbol][3]==instruction,('writer-symbol collision',symbol)
  address_code(m['address']);size=width(m['op'],m['data'])
  indent=m['indent'];replacement=''.join(indent+line+'\n' for line in ['stp x16, x17, [sp, #-32]!','str x30, [sp, #16]','bl '+symbol,'ldr x30, [sp, #16]','ldp x16, x17, [sp], #32'])
  parts.extend((text[previous:m.start()],replacement));previous=m.end();sites.append(dict(offset=m.start(),writer=instruction,symbol=symbol,bytes=size))
 parts.append(text[previous:]);return ''.join(parts),sites

def main():
 ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--inventory',type=Path,required=True);a=ap.parse_args();assert not a.output.exists() and a.source.resolve()!=a.output.resolve()
 expected={r['file']:r['output_sha256'] for r in json.loads(a.inventory.read_text())['rows']};paths=sorted(a.source.glob('*.s'));assert {p.name for p in paths}==set(expected)
 for p in paths:assert hashlib.sha256(p.read_bytes()).hexdigest()==expected[p.name],p
 a.output.mkdir(parents=True);forms={};rows=[]
 for p in paths:
  raw=p.read_text();out,sites=rewrite(raw,forms);(a.output/p.name).write_text(out)
  rows.append(dict(file=p.name,input_sha256=expected[p.name],output_sha256=hashlib.sha256(out.encode()).hexdigest(),stores=len(sites)))
 runtime_path=Path(__file__).resolve().parents[1]/'runtime/bare/guest_call.S'
 runtime=[m for m in STORE.finditer(runtime_path.read_text()) if m['address'].strip().split(',')[0]=='x28'];assert len(runtime)==1
 _,runtime_sites=rewrite(runtime[0][0],forms)
 assembly='#if defined(__SWITCH__) && defined(LIFT_GUEST_STORE_CPU_ONLY)\n#error CPU-only guest-store bypass is forbidden in a Switch binary\n#endif\n.text\n'+''.join(thunk(k,*v) for k,v in sorted(forms.items()))+'.section .note.GNU-stack,"",%progbits\n';(a.output/'guest_store_thunks.S').write_text(assembly)
 report=dict(files=len(rows),ordinary_non_sp_stores=sum(r['stores'] for r in rows),unique_forms=len(forms),rows=rows,forms={k:dict(op=v[0],data=v[1],address=v[2],instruction=v[3],bytes=width(v[0],v[1])) for k,v in forms.items()},runtime_guest_stack_writer=dict(file='runtime/bare/guest_call.S',sites=runtime_sites),host_writers_complete=False,pending_writer='me1_io_hle -> pad_call -> scePadGetControllerInformation: 28-byte guest output under IO4')
 (a.output/'store-manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('rows','forms')},indent=2))
if __name__=='__main__':main()
