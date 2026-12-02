"""T1813: bind reviewed I02, upload through sw2_ftp, inventory same connection."""
from pathlib import Path
import hashlib,json,runpy,types,contextlib,datetime,shutil
root=Path('V:/masseffect/me1-sw2'); out=root/'out/night-20261201'; candidate=out/'I02-quota-native'
def sha(p): return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
v=json.loads((candidate/'verification.json').read_text()); isa=json.loads((candidate/'isa.json').read_text())
expected='4bbbc087d915b8c7fe9faf4e210cd9fdc41dc897b0869e9719302c7c54470f6b'
assert isa['status']=='PASS_ISA_ONLY' and isa['hashes']['verification']==sha(candidate/'verification.json')
for key,item in v['artifacts'].items():
 p=root/item['path']; assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256']==isa['hashes']['artifacts'][key],key
assert v['artifacts']['nro']['sha256']==expected
bindings={}
for name in ['verification.json','isa.json','review-final.txt','startup-review.txt']:
 p=candidate/name; bindings[name]=sha(p)
 if name.endswith('.txt'):
  s=p.read_text(); assert expected in s and 'Conclusi' in s and 'vale' in s and 'PARTIAL_DIAGNOSTIC' in s
module=runpy.run_path('tools/sw2_ftp',run_name='sw2_ftp_t1813')
connect=module['ftp_connect']; put=module['cmd_put']; listing=module['list_entries']; write=module['write_json']
receipt=out/'upload-receipt-I02.json'; assert not receipt.exists(),'Do not repeat upload'
with connect('192.168.1.36',5000,15) as ftp:
 put.__globals__['ftp_connect']=lambda *args,**kwargs:contextlib.nullcontext(ftp)
 args=types.SimpleNamespace(local=str(root/v['artifacts']['nro']['path']),remote='/switch/I02-quota-native-ME1.nro',host='192.168.1.36',port=5000,timeout=15,receipt=str(receipt))
 assert put(args)==0
 entries=listing(ftp,'/switch')
 write(out/'sd-list-I02.json',dict(timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),host=args.host,port=ftp.port,remote_modified=False,directories=[dict(remote='/switch',entries=entries)]))
new=[x for x in entries if x.endswith('.nro') and x.startswith(('N01-','M01-','N02-','N03-','I01-','I02-','I03-'))]
assert 'I02-quota-native-ME1.nro' in new
r=json.loads(receipt.read_text()); assert r['remote_size']==190664760 and r['sha256']==expected and r['verification']
r.update(task='T1813',gate_sha256=bindings,sd_new_candidates=new,sd_new_count=len(new),limit=10,classification='PARTIAL_DIAGNOSTIC',physical_validation=False,repository_commit='PENDING_COMMIT')
write(receipt,r)
print('GATES_AND_SIZE_PASS; SD',len(new),'/10',new)
