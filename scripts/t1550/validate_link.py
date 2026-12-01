"""Validate linked immutable metadata and exact private symbol destinations."""
from pathlib import Path
import struct,json,sys

def validate(path,proofs):
 b=Path(path).read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]]
 def name(no):return names[no:names.index(0,no)].decode() if no else ''
 sn=[name(s[0]) for s in ss];symbols={}
 for s in ss:
  if s[1]!=2:continue
  q=ss[s[6]];strings=b[q[4]:q[4]+q[5]]
  for i in range(s[4],s[4]+s[5],s[9]):
   no,info,other,sec,value,size=struct.unpack_from('<IBBHQQ',b,i);nm=strings[no:strings.index(0,no)].decode() if no else ''
   if nm.startswith(('L_fn_','L_bounded_normal_')):symbols[nm]=(value,sec,info)
 def rows(section,fmt):
  if section not in sn:return []
  s=ss[sn.index(section)];assert s[2]&2 and not s[2]&5,('metadata writable/executable',section)
  size=struct.calcsize(fmt);assert s[5]%size==0
  return list(struct.iter_unpack(fmt,b[s[4]:s[4]+s[5]]))
 expected=[];tails=[]
 for m in proofs:
  for row in m['rows']:
   v,sec,info=symbols[row['symbol']];assert ss[sec][2]&4 and info>>4==0,('not private executable',row)
   expected.append((row['rip'],row['owner'],v,2,2))
  for own,site,kind in m['hooks']:
   if kind=='JMP':
    v,sec,info=symbols[f'L_bounded_normal_{own:x}_{site:x}'];assert ss[sec][2]&4
    tails.append((own,site,v))
 actual=rows('.lift_safe_metadata','<QQQII');assert actual==sorted(expected),('LOCAL rows differ',len(actual),len(expected))
 actual_tail=rows('.lift_bounded_tail','<QQQ');assert actual_tail==sorted(tails),('normal fallback rows differ',len(actual_tail),len(tails))
 return dict(certified_local_rows=len(actual),normal_tail_rows=len(tails),private_executable_targets=True,metadata_read_only=True)
if __name__=='__main__':
 root=Path(sys.argv[2]);proofs=[json.loads(p.read_text()) for p in sorted((root/'proof').glob('code_*.json'))];assert proofs
 print(json.dumps(validate(sys.argv[1],proofs),indent=2))
