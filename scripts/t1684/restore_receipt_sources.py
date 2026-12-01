import pathlib,json,subprocess,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');root=pathlib.Path('/tmp/me1-build/t1681-ab');files={};records=[]
for v in ['A','B']:
 for rp in (R/'out/128c-crash-ab'/v).glob('*compile-receipt.json'):
  d=json.loads(rp.read_text());entries=d.get('sources',[])+d.get('headers',[])
  for e in entries:
   p=pathlib.Path(e['local_path'])
   if p.is_file():continue
   assert p.is_relative_to(root),str(p)
   assert e['origin']=='git'
   spec=(e['repo'],e['commit'],e['git_path'])
   if p in files:assert files[p]==spec;continue
   b=subprocess.check_output(['git','-C',spec[0],'show',spec[1]+':'+spec[2]],stderr=subprocess.PIPE)
   h=hashlib.sha256(b).hexdigest();assert h==e['git_blob_sha256']==e['sha256_after']==e['sha256_before']
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);files[p]=spec;records.append(dict(path=str(p),sha256=h,commit=e['commit'],git_path=e['git_path']))
report=dict(task='T1684 (recuperacion recibos A/B)',status='RESTORED_FROM_RECORDED_GIT_BLOBS_NO_COMPILATION',files=records,original_receipts_unchanged=True)
(R/'out/128d-crash-ab-prepared/receipt-sources-restored.json').write_text(json.dumps(report,indent=2)+'\n');print('restored',len(records),'files from Git blobs; no recompilation')
