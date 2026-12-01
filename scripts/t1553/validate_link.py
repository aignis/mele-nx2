"""Validate linked immutable metadata and exact private symbol destinations."""
from pathlib import Path
import struct,json,sys

def validate(path,proofs,native=()):
 b=Path(path).read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]]
 def name(no):return names[no:names.index(0,no)].decode() if no else ''
 sn=[name(s[0]) for s in ss];symbols={}
 for s in ss:
  if s[1]!=2:continue
  q=ss[s[6]];strings=b[q[4]:q[4]+q[5]]
  for i in range(s[4],s[4]+s[5],s[9]):
   no,info,other,sec,value,size=struct.unpack_from('<IBBHQQ',b,i);nm=strings[no:strings.index(0,no)].decode() if no else ''
   if nm.startswith(('L_fn_','L_bounded_normal_','_shim_')):symbols[nm]=(value,sec,info)
 def rows(section,fmt):
  if section not in sn:return []
  s=ss[sn.index(section)];assert s[2]&2 and not s[2]&5,('metadata writable/executable',section)
  size=struct.calcsize(fmt);assert s[5]%size==0
  return list(struct.iter_unpack(fmt,b[s[4]:s[4]+s[5]]))
 expected=[];tails=[]
 for m in proofs:
  for row in m['rows']:
   v,sec,info=symbols[row['symbol']];assert ss[sec][2]&4 and info>>4==0,('not private executable',row)
   expected.append((row['rip'],row['owner'],v,2,0x32500002))
  for own,site,kind in m['hooks']:
   if kind=='JMP':
    v,sec,info=symbols[f'L_bounded_normal_{own:x}_{site:x}'];assert ss[sec][2]&4
    tails.append((own,site,v))
 def decoded(section,fmt,field):
  raw=rows(section,fmt)
  if not raw:return []
  sec=ss[sn.index(section)];stride=struct.calcsize(fmt);answer=[]
  for i,row in enumerate(raw):
   row=list(row);row[field]=sec[3]+i*stride+field*8+row[field]
   assert any(s[2]&4 and s[3]<=row[field]<s[3]+s[5] for s in ss),('nonexecutable destination',section,row)
   answer.append(tuple(row))
  return answer
 actual=decoded('.lift_safe_metadata_v2','<QQqII',2);assert actual==sorted(expected),('LOCAL rows differ',len(actual),len(expected))
 actual_tail=decoded('.lift_bounded_tail_v2','<QQqQ',2);assert actual_tail==[(*x,0x32544c494154) for x in sorted(tails)],('tail rows differ',len(actual_tail),len(tails))
 actual_native=decoded('.lift_bounded_native_v2','<Qq',1)
 expected_native=[(0x32564954414e,symbols[r['symbol']][0]+r['addend']) for r in native]
 assert actual_native==expected_native,('native whitelist differs',len(actual_native),len(expected_native))
 ranges=[(s[3],s[3]+s[5]) for i,s in enumerate(ss) if sn[i] in ['.lift_safe_metadata_v2','.lift_bounded_tail_v2','.lift_bounded_native_v2']]
 for sec in ss:
  if sec[1]!=4 or not sec[2]&2:continue
  for i in range(sec[4],sec[4]+sec[5],sec[9]):
   at,info,addend=struct.unpack_from('<QQq',b,i);assert not any(lo<=at<hi for lo,hi in ranges),('dynamic relocation into immutable metadata',at)
 for i,sec in enumerate(ss):
  if sec[1]==6:
   for pos in range(sec[4],sec[4]+sec[5],16):
    tag,value=struct.unpack_from('<qQ',b,pos);assert tag!=22 and not(tag==30 and value&4),'DT_TEXTREL'
 return dict(certified_local_rows=len(actual),normal_tail_rows=len(tails),private_executable_targets=True,metadata_read_only=True,native_rows=len(actual_native),metadata_format=2,metadata_dynamic_relocations=0)
if __name__=='__main__':
 root=Path(sys.argv[2]);proofroot=root.parent/'130-bounded-cpu';proofs=[json.loads(p.read_text()) for p in sorted((proofroot/'proof').glob('code_*.json'))];assert len(proofs)==466
 native=json.loads((root/'native-binding.json').read_text());native=[r for p in native['providers'] for r in p['rows']]
 print(json.dumps(validate(sys.argv[1],proofs,native),indent=2))
