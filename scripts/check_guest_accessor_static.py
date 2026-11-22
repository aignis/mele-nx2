"""Reject accessor binaries with calls, stack/vector/FP/NZCV writes or non-x16 operands."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--linux',type=Path,required=True);p.add_argument('--switch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
def instructions(exe,symbol):
 text=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble='+symbol,str(exe)],text=True)
 rows=[]
 for line in text.splitlines():
  m=re.match(r'\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+([a-z0-9.]+)\s*(.*)',line)
  if m:
   op,args=m.groups();rows.append((op,args.split('//')[0].strip()))
   if op=='ret':break
 assert rows and rows[-1][0]=='ret',(symbol,text)
 return rows
records={}
for label,exe in [('linux',a.linux),('switch',a.switch)]:
 rows=instructions(exe,'_recomp_guest_context_v2')
 for op,args in rows:
  assert op in ['mrs','ldr','add','cbnz','adrp','ret'],(label,op,args)
  assert set(re.findall(r'\b(?:[xwqdsv][0-9]+|sp)\b',args))<={'x16'},(label,args)
  if op=='mrs':assert args in ['x16, tpidr_el0','x16, tpidrro_el0']
 if label=='switch':
  tp=instructions(exe,'__aarch64_read_tp')
  assert tp==[('mrs','x0, tpidrro_el0'),('ldr','x0, [x0, #504]'),('ret','')],tp
 records[label]={'sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'instructions':rows}
a.out.write_text(json.dumps({'status':'PASS','scope':'linked accessor has no C calls, stack, vectors, FP or NZCV writes; x16 only; linked libnx TP sequence matches','binaries':records},indent=2)+'\n');print('ASM_ACCESSOR_STATIC_PASS linux_and_switch')
