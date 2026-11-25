import json,sys,struct
from pathlib import Path
def validate(records):
 entries={r['call_id']:r for r in records if r['kind']=='candidate-entry'};matches=[]
 for r in records:
  if r['kind']!='store-execution':continue
  e=entries[r['call_id']];assert (r['instance'],r['block'])==(e['instance'],e['block'])
  assert (e['FrameNum'],e['LastFrameNum']) ==(2,1)
  base=int(e['fields'][0],16)+2*e['block']*e['count'];off=int(r['address'],16)-base
  assert off>=0 and off+r['width']<=2*e['count']
  values=struct.unpack('<'+'H'*(r['width']//2),bytes.fromhex(r['new']))
  expected=[(v&8191)|e['flags']|24576 for v in e['source_dwords'][off//2:(off+r['width'])//2]]
  assert list(values)==expected,(r,expected)
  matches.append(dict(seq=r['seq'],call_id=r['call_id'],instance=r['instance'],FrameNum=e['FrameNum'],LastFrameNum=e['LastFrameNum'],block=e['block'],address=r['address'],source_dwords=e['source_dwords'][off//2:(off+r['width'])//2],written_u16=list(values),same_value=r['old']==r['new']))
 assert matches,'No positive executed store matched its source; this is not a passing observation.'
 return matches
if __name__=='__main__':
 r=validate([json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()]);print(json.dumps(r,indent=2))
