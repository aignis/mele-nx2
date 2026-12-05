"""Bind T3592 incremental CP objects to exact selected T3569 baseline."""
import json,pathlib,subprocess,hashlib,difflib,datetime,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=pathlib.Path(__file__).resolve().parents[2];O=R/'out/t3592';G=['git','--git-dir='+str(R/'.git')]
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(pathlib.Path(p).read_text())
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p])
base=load(R/'out/t3569/CP/link-selection.json');new=load(O/'objects/objects.json');patch=[];bindings=[]
for row in new['objects']:
 old=next(x for x in base['objects']if x['member']==row['member']);assert sha(old['path'])==old['sha256'];assert sha(row['path'])==row['sha256']
 rec=load(row['receipt']);assert sha(row['receipt'])==row['receipt_sha256'];body=dict(rec);digest=body.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==digest
 assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256']
 for x in rec['sources']+rec['headers']:
  if x.get('origin')=='git':assert hashlib.sha256(blob(x['commit'],x['git_path'])).hexdigest()==x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 oldrec=load(old['receipt']);a=oldrec['sources'][0];b=rec['sources'][0];path=b['git_path'];assert a['git_path']==path
 patch+=difflib.unified_diff(blob(a['commit'],path).decode().splitlines(True),blob(b['commit'],path).decode().splitlines(True),fromfile='selected-T3569/'+path,tofile='T3592/'+path)
 bindings.append(dict(member=row['member'],baseline=old,new=row,source_sha256=b['sha256_before'],source_commit=b['commit']))
clock_path='runtime/switch/source/lift_capture_clock.h'
patch+=difflib.unified_diff([],blob(new['commit'],clock_path).decode().splitlines(True),fromfile='/dev/null',tofile='T3592/'+clock_path)
(O/'selected-source-delta.patch').write_text(''.join(patch))
local=load(O/'local/tests.json');checks=load(O/'checks/tests.json');assert len(local['cases'])==8 and local['status']=='PASS' and len(checks)==2
# Later build-script commits do not change the tested source bytes.
for row in new['objects']:
 rec=load(row['receipt']);x=rec['sources'][0]
 assert hashlib.sha256(blob(local['commit'],x['git_path'])).hexdigest()==x['sha256_before']
remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/3592-cp-coordinator'],text=True).split()[0]
result=dict(task='T3592',status='READY_FOR_E2_COMPOSITION_REVIEW_ISA_AND_SWITCH_VALIDATION',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),repository=str(R),source_commits=sorted(set(x['source_commit']for x in bindings)),remote_verified=remote,baseline_selection=str(R/'out/t3569/CP/link-selection.json'),baseline_selection_sha256=sha(R/'out/t3569/CP/link-selection.json'),baseline_nro_sha256='c8069db199cac43d06876dd6fe5fe1dec0ee51f8cdae31dba7af2761dc0a5367',changed_objects=bindings,delta=str(O/'selected-source-delta.patch'),delta_sha256=sha(O/'selected-source-delta.patch'),local_tests=dict(sequence=str(O/'local/tests.json'),sequence_sha256=sha(O/'local/tests.json'),identity_errors=str(O/'checks/tests.json'),identity_errors_sha256=sha(O/'checks/tests.json')),composition='Apply CP selection delta over E2 F4+Blackbox+mutex; preserve corrected overlay 55093066 and all existing acquisition timeout/drain/ticket/cut gates. No changes to E2 baseline or artifacts.',physical_criterion='capture after MARK, matching immutable identity/generation, three admitted/waited tickets, consecutive C0..C3 plus cut after third DONE, closed writers',limits=['No graphical PASS or physical acquisition success claimed','Five new objects have generated source-to-object receipts; inherited inputs only conserved by hash, no global provenance PASS','Local controlled CPU producer validates sequencing; Switch validates graphics','Scene readiness remains unknown'],FTP=False,free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp']})
(O/'delivery.json').write_text(json.dumps(result,indent=2));print('READY',len(bindings),'objects; 8 sequence + 2 identity/error checks; tested/compiled sources identical')
