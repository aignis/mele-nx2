import pathlib,subprocess,json,hashlib,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2138-parser';M=W/'metadata/tasks/T2138';M.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();blob=lambda c,p:subprocess.check_output(G+['show',c+':'+p]);digest=lambda b:hashlib.sha256(b).hexdigest()
import functools
blob=functools.lru_cache(maxsize=None)(blob)
base='25b206be3f2d1cc59851f69a300811116efd33d4';source='f09f6a564fba901078b1af163bc1cdd8da52c808';old='76d7206e063db2ff92281e498fdbdd98695cc086'
paths=subprocess.check_output(G+['diff','--name-only',old,source],text=True).splitlines();assert len(paths)==10
rows=[]
for p in paths:
 actual=(W/p).read_bytes().replace(b'\r\n',b'\n');expected=blob(source,p);assert actual==expected,p
 if p.startswith('renderer/'):
  assert blob(base,p)==blob(old,p),p
 rows.append(dict(path=p,source_blob_sha256=digest(expected),integrated_canonical_sha256=digest(actual)))
V=json.loads(blob(source,'metadata/t2095/verification.json'));T=R/'out/t2095-fetch-parser';assert V['bank']['status']=='PASS_DIFFERENTIAL_AND_SERIALIZATION'
assert (T/'bank-run.log').read_text().strip()==V['bank']['output'].strip()
objects=[];dependencies={}
for row in V['objects']:
 obj=T/row['member'];receipt=T/(row['member']+'.receipt.json');assert sha(obj)==row['sha256'];assert sha(receipt)==row['receipt_sha256'];rec=json.loads(receipt.read_text())
 local=rec['sources']+[h for h in rec['headers'] if h.get('origin')=='git']
 changed=[]
 for h in local:
  path=h['git_path'];assert digest(blob(V['source_commit'],path))==h['git_blob_sha256']
  # Selected paths have source bytes; other dependencies retain integration bytes.
  integrated=blob(source,path) if path in paths else blob(base,path)
  if digest(integrated)!=h['git_blob_sha256']:changed.append(path)
 objects.append(dict(member=row['member'],sha256=sha(obj),receipt_sha256=sha(receipt),reused_compile_evidence=True,dependency_changes=sorted(set(changed)),object_reusable_without_recompile=not changed))
d=dict(task='T2138',status='PASS_EXACT_SELECTED_DELTA_PARTIAL_PORT',base_commit=base,selected_from=source,source_parent=old,selected_paths=rows,patch_sha256=sha(O/'selected.patch'),reused_bank={'fixtures':192,'rerun':False,'result':V['bank'],'log_sha256':sha(T/'bank-run.log')},reused_consumers=objects,consumer_count=len(objects),limits=['Partial parser port only: not complete #5112 or F2 conjunto.','No SharpFetch, Runtime, BackingPages, zlib, inlining or #5219.','Optional API, vector attribute layout and semantic order preserved; inst_offset u8 truncation retained.','Compile evidence reused, no tests/compilation rerun. Any changed compiled dependency requires rebuild before object reuse.','No new NRO; no E1 active bank modifications.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(d,indent=2)+'\n')
print('PASS selected paths',len(rows),'consumers',len(objects),'with dependency changes',sum(bool(x['dependency_changes']) for x in objects))

