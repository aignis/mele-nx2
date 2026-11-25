import re,json,sys
from pathlib import Path
from validate_trace import validate
records=[];current=None;pending={};seq=0
for line in Path(sys.argv[1]).read_text().splitlines():
 if line.startswith('T96_ENTRY '):
  v={k:int(x,0) for k,x in re.findall(r'(\w+)=(0x[0-9a-f]+|[0-9]+)',line)};assert v['back']==v['instance']
  current=dict(kind='candidate-entry',call_id=v['call'],instance=hex(v['instance']),gpu_context=hex(v['context']),FrameNum=v['frame'],LastFrameNum=v['last'],block=v['block'],count=v['count'],fields=[hex(v['meta'])],source=hex(v['source']),flags=v['flags']&65535,next_packet=hex(v['packet']),source_dwords=[])
  records.append(current)
 elif line.startswith('T96_STORE_BEFORE '):
  v={k:int(x,0) for k,x in re.findall(r'(\w+)=(0x[0-9a-f]+|[0-9]+)',line)};pending[v['call'],v['addr']]=dict(kind='store-execution',call_id=v['call'],instance=current['instance'],block=current['block'],address=hex(v['addr']),width=v['width'],old='',new='');current=pending[v['call'],v['addr']];side='old'
 elif line.startswith('T96_STORE_AFTER '):
  v={k:int(x,0) for k,x in re.findall(r'(\w+)=(0x[0-9a-f]+|[0-9]+)',line)};current=pending.pop((v['call'],v['addr']));records.append(current);side='new'
 elif current and re.match(r'^0x[0-9a-f]+:',line):
  vals=[int(x,16) for x in re.findall(r'0x[0-9a-f]+',line.split(':',1)[1])]
  if current['kind']=='candidate-entry':current['source_dwords'].extend(vals)
  else:current[side]+=''.join(x.to_bytes(2,'little').hex() for x in vals)
for r in records:
 seq+=1;r['seq']=seq
 if r['kind']=='candidate-entry':assert len(r['source_dwords'])==r['count']
 else:assert len(bytes.fromhex(r['old']))==len(bytes.fromhex(r['new']))==r['width']
assert not pending
matches=validate(records)
out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);(out/'qemu-records.json').write_text(json.dumps(records,indent=2)+'\n');(out/'qemu-positive.json').write_text(json.dumps(matches,indent=2)+'\n');print('Validated stores',len(matches))
