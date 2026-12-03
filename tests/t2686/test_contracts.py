"""Immediate SHR recognizer accepts only exact supported F4 encodings."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2548/t1190'))
from region import flag_contract,Rejected
n=0
for reg,index in [('RAX',19),('R9',9),('RCX',21),('RDX',22)]:
 for count in [1,2,31,32,63]:
  raw=f'lsr x0, x{index}, #{count}\n ubfx x2, x{index}, #{count-1}, #1\n ubfx x3, x{index}, #63, #1\n orr x2, x3, x2, lsl #1\n cmn xzr, x0\n rmif x2, #0, #3\n mov x{index}, x0'
  i=dict(Op='SHR',PC=0,Text=f'SHR {reg}, {hex(count)}',Args=[],SkipFlags=False)
  assert flag_contract(i,raw,False)['kind']=='shr-immediate64';n+=1
  for invalid in [raw.replace('#0, #3','#0, #2'),raw.replace(f'#{count-1}, #1',f'#{count}, #1')]:
   try:flag_contract(i,invalid,False)
   except Rejected:pass
   else:raise AssertionError('accepted incorrect encoding')
for count in [0,64,128]:
 try:flag_contract(dict(Op='SHR',PC=0,Text=f'SHR RAX, {hex(count)}',Args=[],SkipFlags=False),'cmn xzr,x0\nrmif x2,#0,#3',False)
 except Rejected:pass
 else:raise AssertionError('accepted zero masked count')
print(f'PASS {n} supported contracts; 40 mutated encodings and 3 zero-masked counts rejected')
