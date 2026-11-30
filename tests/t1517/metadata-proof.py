from pathlib import Path
import struct,json,sys,hashlib,copy
O=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(O/'source'));from safe_dispatch_corpus import transform

def inspect(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]];sn=[names[s[0]:names.index(0,s[0])].decode() if s[0] else '' for s in ss];meta=ss[sn.index('.lift_safe_metadata')];assert meta[2]&2 and not meta[2]&5;rows=list(struct.iter_unpack('<QQQII',b[meta[4]:meta[4]+meta[5]]));assert len(rows)==5
 for rip,owner,host,kind,abi in rows:assert any(s[2]&4 and s[3]<=host<s[3]+s[5] for s in ss) and kind==abi
 assert [r[0] for r in rows]==sorted(r[0] for r in rows);assert rows[0][0:2]==rows[1][0:2] and rows[0][2]!=rows[1][2]
 globals=[]
 for s in ss:
  if s[1]!=2:continue
  q=ss[s[6]];strings=b[q[4]:q[4]+q[5]]
  for i in range(s[4],s[4]+s[5],s[9]):
   no,info,other,sec,v,size=struct.unpack_from('<IBBHQQ',b,i)
   if no and info>>4 in (1,2):globals.append(strings[no:strings.index(0,no)].decode())
 assert not any(n.startswith('L_fn_') for n in globals);assert {n for n in globals if n.startswith('_fn_0x')}=={'_fn_0x100000','_fn_0x200000'}
 return dict(path=str(p),metadata_rows=len(rows),read_only=True,execute_targets=True,local_labels_not_global=True,entry_continuation_host_addresses_distinct=True,sha256=hashlib.sha256(b).hexdigest())
reports=[inspect(O/'tests/pilot/arm'),inspect(O/'tests/pilot-profile/arm'),inspect(O/'tests/pilot-production/arm')]
# Manifest bootstrap uses the already passing typed-veneer ABI fixture; any real
# corpus veneer still needs its own semantic/precondition review and regression.
text=(O/'tests/pilot/guest.S').read_text();text=text[:text.index('#if defined(LIFT_SAFE_DISPATCH)')];proof=O/'tests/results.json';v=dict(target='0x100020',owner='0x100000',symbol='_lift_safe_veneer_fixture',abi='call-veneer-v1',native_frame_bytes=16,guest_return_bytes=8,source_sha256=hashlib.sha256(text.encode()).hexdigest(),proof_path=str(proof),proof_sha256=hashlib.sha256(proof.read_bytes()).hexdigest())
new,m=transform(text,[v]);assert m['call_veneers']==1 and sum(r['kind']==3 for r in m['rows'])==1 and '.globl L_fn_' not in new
negative=0
for field,value in [('source_sha256','0'*64),('proof_sha256','0'*64),('target','0x100021'),('symbol','_fn_0x100020'),('abi','entry'),('native_frame_bytes',0),('guest_return_bytes',0)]:
 bad=dict(v);bad[field]=value
 try:transform(text,[bad])
 except AssertionError:negative+=1
 else:raise AssertionError(('accepted bad veneer',field))
try:transform(text,[v,v])
except AssertionError:negative+=1
else:raise AssertionError('accepted ambiguous veneer')
(O/'tests/metadata-proof.json').write_text(json.dumps(dict(ELF=reports,typed_veneer_manifest=True,negative_veneer_cases=negative,scope='Read-only exact-address metadata and schema/proof binding; does not certify arbitrary veneer body semantics'),indent=2));print('PASS read-only linked metadata, private continuations, typed veneer manifest and',negative,'negative cases')
