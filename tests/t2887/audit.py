"""Verify native reference against accepted object instructions, excluding relocated BL operands."""
from pathlib import Path
import subprocess,re,json,hashlib
R='/mnt/v/masseffect/me1-sw2/out/';O=Path('V:/masseffect/me1-sw2/out/t2887')
def command(*args):return subprocess.check_output(['wsl','-d','Ubuntu','--',*args],text=True)
def ins(p,a,b):
 txt=command('aarch64-linux-gnu-objdump','-d','--start-address='+str(a),'--stop-address='+str(b),p)
 return [(m[0],m[1]) for m in re.findall(r'^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s+(\S+)',txt,re.M)]
results=[]
for file,sym,new in [('code_245','_fn_0xe90700','_fn_0xe90700_body'),('code_386','_fn_0x1753e10','_fn_0x1753e10')]:
 p=R+'t2354-f41/thor/'+file+'.o';nm=command('aarch64-linux-gnu-nm','-n',p)
 rows=[(int(m[0],16),m[1]) for m in re.findall(r'^([0-9a-f]+) T (_fn_0x[0-9a-f]+)$',nm,re.M)]
 start=next(a for a,n in rows if n==sym);stop=next(a for a,n in rows if a>start);old=ins(p,start,stop)
 nm=command('aarch64-linux-gnu-nm','-n',R+'t2887/paired.elf');a=int(re.search(r'^([0-9a-f]+) T '+new+'$',nm,re.M)[1],16)
 cur=ins(R+'t2887/paired.elf',a,a+len(old)*4)
 assert len(old)==len(cur)
 bad=[(i,x,y) for i,(x,y) in enumerate(zip(old,cur)) if x!=y and not(x[1]==y[1]=='bl')];assert not bad,bad
 results.append(dict(object=file,function=sym,reference_symbol=new,instructions=len(old),non_call_instruction_bytes_identical=True,relocated_bl_operands_excluded=sum(x[1]=='bl' for x in old),normalized_instruction_sha256=hashlib.sha256(json.dumps([('BL' if x[1]=='bl' else x[0]) for x in old]).encode()).hexdigest()))
(O/'native-object-audit.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
