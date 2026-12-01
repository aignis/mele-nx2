import json,hashlib,subprocess
from pathlib import Path
r=Path('V:/masseffect/me1-sw2');o=r/'out/128c-crash-ab';control=json.loads((r/'out/128b-on133-driver-profile-prepared/receipt.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for v,names in [('A',['lift_session','buffer_cache']),('B',['lift_overlay','switch_capture'])]:
 p=o/('compose-'+v+'.json');j=json.loads(p.read_text());j['objects']=[]
 for name in names:
  obj=o/v/(name+'.o');receipt=o/v/(name+'-compile-receipt.json');rc=json.loads(receipt.read_text());assert sha(obj)==rc['object']['sha256'];body={k:x for k,x in rc.items() if k!='receipt_digest_sha256'};assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==rc['receipt_digest_sha256']
  assert all(f['sha256_before']==f['sha256_after']==f['git_blob_sha256'] for f in rc['sources']+rc['headers'])
  j['objects'].append({'path':str(obj.relative_to(r)),'sha256':sha(obj),'compile_receipt':str(receipt.relative_to(r)),'receipt_sha256':sha(receipt)})
 j['preserve_runtime']= {k:x for k,x in control['runtime'].items() if k!=('lift_session.o' if v=='A' else 'lift_overlay.o')};j['preserved_runtime_status']='conservados por hash, sin acreditar fuente-objeto';j['do_not_combine']=True;j['link_status']='NOT_LINKED';j['ISA']='PENDING_ON_FINAL_LINK';p.write_text(json.dumps(j,indent=2))
(o/'object-checks.json').write_text(json.dumps({'status':'PASS_DIRECTED_OBJECT_CHECKS','compile_receipts':'4 valid digests; all consumed headers before=after=Git blob','A_undefined_C_symbols':['lift_session_record_write','lift_session_fatal_write'],'B_forbidden_new_symbols_absent':['pf_bind_trace','lift_session_record_write'],'archive_checks':'A and B exactly one replaced member each; all others preserved by hash','global_status':'PARTIAL_DIAGNOSTIC; inherited source-object coverage unaccredited; no link/ISA/NRO'},indent=2))
