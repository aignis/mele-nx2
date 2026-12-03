"""Directed native header boundary checks using persistent R0 V3 fixtures."""
from pathlib import Path
import argparse,json,subprocess
import consume as c
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args();rows=[]
for mode in ('plain','asan-ubsan'):
 r=c.run(a.fixtures/(mode+'-normal.partial'),a.repo,a.output/'native/decode')
 packets=[e for e in r['observations'] if e['kind']=='PACKET']
 ib=[e for e in packets if e['route']==0 and len(e['stream_version']['path'])==2]
 ce=[e for e in packets if e['route']==1 and len(e['stream_version']['path'])==2]
 value=lambda e:int.from_bytes(bytes.fromhex(e['observed_bytes_hex'])[4:8],'little')
 assert list(map(value,ib))==[0xaaaa,0xbbbb]
 assert list(map(value,ce))==[0x3333,0x4444]
 assert [e['binding']['ticket'] for e in ib]==[1,2]
 assert all(e['native_header']['words']==e['count'] for e in packets)
 assert r['missing_inputs'] and not r['backend_executed'] and not r['owners_reproduced']
 (a.output/(mode+'-result.json')).write_text(json.dumps(r,indent=2)+'\n')
 rows.append(dict(case=mode+'-IB-CE-versions',packets=len(packets),status='PASS'))
 for name in ('invalid','interrupted','corrupt','budget','overflow','source_bound'):
  try:c.run(a.fixtures/(mode+'-'+name+'.partial'),a.repo,a.output/'native/decode')
  except ValueError as e:rows.append(dict(case=mode+'-'+name,status='PASS_REJECTED',reason=str(e)))
  else:raise AssertionError(name)
for raw,count in ((0,1),(0xc0001000,1),(0xffffffff,16385)):
 r=subprocess.run([str(a.output/'native/decode')],input=f'{raw} {count}\n',text=True,capture_output=True)
 assert r.returncode
 rows.append(dict(case=f'native-invalid-{raw}',status='PASS_REJECTED'))
(a.output/'tests.json').write_text(json.dumps(dict(task='T2793',tests=rows),indent=2)+'\n')
print('PASS',len(rows))
