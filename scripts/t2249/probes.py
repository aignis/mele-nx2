"""Resolve trap PCs from fresh source guest comments and certify exact ELF words."""
import re

def resolve(sources,symbols,word,probes):
 wanted={int(p['guest_pc'],16) for p in probes};found={k:[] for k in wanted}
 # Source line accounting is independently checked at every retained ELF label.
 for source in sources:
  text=source.read_text();relevant={int(x,16) for x in re.findall(r'// 0x([0-9a-f]+):',text)}&wanted
  if not relevant:continue
  active=False;pc=None;guest=None
  for lineno,line in enumerate(text.splitlines(),1):
   s=line.strip()
   if s.startswith('.globl _fn_'):
    active=True;guest=None;pc=None
   if not active:continue
   m=re.fullmatch(r'([A-Za-z_][A-Za-z_0-9]*):',s)
   if m and m[1] in symbols and m[1].startswith(('_fn_','L_fn_')):
    if pc is not None:assert pc==symbols[m[1]],(source.name,lineno,m[1],hex(pc),hex(symbols[m[1]]))
    pc=symbols[m[1]];continue
   m=re.match(r'// 0x([0-9a-f]+):',s)
   if m:guest=int(m[1],16);continue
   if not s or s.startswith('//') or s.endswith(':') or pc is None:continue
   if s.startswith('.p2align '):pc=(pc+(1<<int(s.split()[1]))-1)&~((1<<int(s.split()[1]))-1);continue
   if s.startswith(('.globl ','.section ','.asciz ','.popsection','.pushsection')):continue
   if s.startswith('.'):
    if s.startswith('.word '):pc+=4*len(s[6:].split(','));continue
    if s.startswith('.quad '):pc+=8*len(s[6:].split(','));continue
    raise AssertionError((source.name,lineno,'unclassified directive',s))
   if guest in relevant:found[guest].append(dict(pc=pc,instruction=s,source=source.name,line=lineno,word=word(pc)))
   pc+=4
 result=[]
 for p in probes:
  options=[x for x in found[int(p['guest_pc'],16)] if x['word']==int(p['original'],16)]
  assert len(options)==1,(p,options)
  x=options[0];p['host_pc']=hex(x['pc']);result.append(dict(guest_pc=p['guest_pc'],host_pc=p['host_pc'],original=p['original'],source=x['source'],source_line=x['line'],instruction=x['instruction']))
 return result
