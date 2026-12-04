"""Wire-level GDS regressions plus the complete historical T2755 bank."""
from pathlib import Path
import hashlib,json,struct,subprocess,types,sys
import consume
REPO=Path(__file__).resolve().parents[2]
O=Path(sys.argv[1]) if len(sys.argv)>1 else Path('V:/masseffect/me1-sw2/out/t2851')
O.mkdir(parents=True,exist_ok=True)
def blob(commit,path):return subprocess.check_output(['git','-C',str(REPO),'show',commit+':'+path])
# Preserve every old positive/negative case, substituting only this corrected consumer.
historical=types.ModuleType('historical');historical.__dict__['__name__']='historical'
exec(compile(blob('f9fd7bc8','scripts/t2755/test.py'),'historical-test','exec'),historical.__dict__)
historical.adapter=consume
historical.run(REPO,Path('V:/masseffect/me1-sw2/out/t2736'),O/'historical')
rows=[]
def wire(n,payload=None,count=None,route=2,op=4,packetop=0x49):
 words=struct.pack('<7I',0xc0050000|(packetop<<8),0,0,0,0,0,0)
 if payload is None:payload=struct.pack('<3Q',0x900000,17,n)
 data=bytearray(128);data[:7]=b'ME1CPv3';struct.pack_into('<I',data,8,3)
 seq=0
 def emit(kind,address=0,num=0,aux=0,payload=b'',eventroute=2):
  nonlocal seq,data
  seq+=1;h=bytearray(160);struct.pack_into('<II14Q',h,0,kind,eventroute,seq,seq,42,11,22,33,1,address,0,num,aux,0,len(payload),len(payload));h[128:160]=hashlib.sha256(payload).digest();data+=h+payload
 emit(15,0x800000,7,payload=words)
 emit(3)
 emit(4)
 emit(6,0x800000,7)
 emit(7,0x800000,7,0xc0050000|(packetop<<8),words)
 emit(10,num=n if count is None else count,aux=op,payload=payload,eventroute=route)
 emit(5)
 footer=bytearray(128);struct.pack_into('<6Q',footer,0,0,seq,seq,0,seq,0);footer[96:128]=hashlib.sha256(data).digest()
 emit(14,payload=footer)
 return data

def case(name,data,accepted):
 path=O/(name+'.partial');path.write_bytes(data);sink=consume.Journal()
 try:r=consume.consume(path,sink,REPO)
 except consume.Rejected as e:
  assert not accepted,(name,str(e));assert not sink.records
  rows.append(dict(case=name,status='PASS_REJECTED',reason=str(e)))
 else:
  assert accepted,name
  event=next(e for e in sink.records if e['kind']=='GPU_RECORD')
  if name.startswith('gds-'):
   assert event['count']==int(name.split('-')[-1])
   assert len(bytes.fromhex(event['observed_bytes_hex']))==24
  rows.append(dict(case=name,status='PASS_ACCEPTED',events=r['events']))
for n in [0,1,2,3,4,65535]:case('gds-'+str(n),wire(n),True)
for size in [0,8,16,23,25,32]:case('physical-bytes-'+str(size),wire(7,payload=bytes(size)),False)
case('count-mismatch',wire(7,count=8),False)
case('num-dwords-overflow',wire(65536),False)
case('gds-index-overflow',wire(7,payload=struct.pack('<3Q',0x900000,65536,7)),False)
case('wrong-packet',wire(7,packetop=0x10),False)
case('wrong-operation',wire(7,op=3),False)
case('wrong-route',wire(7,route=0),False)
case('generic-producer-valid',wire(3,op=2),True)
case('truncated-wire',wire(7)[:-1],False)
bad=wire(7);bad[128+160]^=1;case('corrupt-hash',bad,False)
# The old consumer must reject num_dwords != three with the same valid wire bytes.
old=types.ModuleType('old');exec(compile(blob('f9fd7bc8','scripts/t2755/consume.py'),'old-consumer','exec'),old.__dict__)
p=O/'gds-7.partial';p.write_bytes(wire(7))
try:old.consume(p,old.Journal(),REPO)
except old.Rejected as e:assert str(e)=='MISSING_PRODUCER_PAYLOAD'
else:raise AssertionError('old consumer unexpectedly accepted GDS7')
(O/'tests.json').write_text(json.dumps(dict(task='T2851',status='PASS_WIRE_GDS_AND_HISTORICAL',historical_cases=30,new_cases=rows,mutation='Old consumer rejects GDS7; corrected consumer accepts',scope='CP consumption only; no renderer execution'),indent=2)+'\n')
print('PASS',len(rows),'wire cases + 30 unchanged historical cases; old-consumer regression reproduced')
