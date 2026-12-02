import os
from pathlib import Path
import json,hashlib,gzip,shutil,datetime,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text());inv=json.loads((O/'save-inventory.json').read_text());proof=json.loads((O/'startup-proof.json').read_text())
assert sha(m['binary']['path'])==m['binary']['sha256']
for x in inv['files']:
 for root in [inv['original_root'],inv['working_root']]:assert sha(Path(root.replace('V:', '/mnt/v').replace(chr(92),'/'))/x['relative'])==x['sha256']
receipts=[]
for n in ['main','heap_probe','lift_heap','task_probe','sw_libc_shims','lift_guest_arena']:
 r=json.loads((O/(n+'-receipt.json')).read_text());assert r['compile_returncode']==0 and r['object']['sha256']==sha(O/(n+'.o'))
 for x in r['sources']+r['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
 receipts.append(dict(path=n+'-receipt.json',sha256=sha(O/(n+'-receipt.json'))))
selected=[dict(path=x,sha256=sha(x)) for x in m['link_command'] if x.endswith(('.o','.a'))]
core=next(x for x in selected if Path(x['path']).name=='lift_heap_core.o');assert core['sha256']=='db44ef89e45f9a58d7fcf8f785dce3683ed0962cc576fc435017561de92ca5bf'
progress=[];maps=[];heap=[];last=''
with gzip.open(O/'device/startup.log.gz','rt',errors='replace') as f:
 for l in f:
  if l.startswith('T1964_PROGRESS '):progress.append(dict(t.split('=',1) for t in l.split()[1:]))
  if l.startswith('[dm]'):maps.append(l.strip())
  if l.startswith(('LIFT_HEAP_INIT','T1957_HEAP seq','T1948_')):heap.append(l.strip())
  last=l.strip()
backlog=[x for x in progress if int(x['waiting'])>100]
queue=dict(samples=len(progress),last=progress[-1] if progress else None,peak_waiting=max((int(x['waiting']) for x in progress),default=0),first_backlog=backlog[0] if backlog else None,last_backlog=backlog[-1] if backlog else None,limits='Counts/order only; no wallclock per event and no causal inference of reading speed. Prior T1964 demonstrates production exceeding consumption over its backlog interval.')
if len(backlog)>1:queue.update(enqueue_delta=int(backlog[-1]['enqueue'])-int(backlog[0]['enqueue']),finish_delta=int(backlog[-1]['finish'])-int(backlog[0]['finish']))
result=dict(task='T1966',source_commit=json.loads((O/'main-receipt.json').read_text())['sources'][0]['commit'],baseline_commit='8f464fc3735ffd4b546a861ab19a2e61ab8ad3af',binary=m['binary'],plan='docs/PLAN-RENDIMIENTO.md THOR',configuration=json.loads((O/'task-start.json').read_text()),selected_inputs=selected,new_receipts=receipts,known_differences=[str(json.loads((O/'task-start.json').read_text())['known_difference']),'Thor only; Switch unchanged; original core retained','Direct arena relocated; no renderer equivalence: inherited renderer/range consumers not expanded; CPU loading bank only'],tests={n:json.loads((O/n).read_text())['status'] for n in ['test.json','heap-test.json','owner-test.json','task-test.json','layout-test.json']},queue=queue,direct_maps=maps,heap_and_identity=heap,returncode=proof['returncode'],stop_reason=proof['stop_reason'],last_line=last,originals_unchanged=True,collection=json.loads((O/'collection-verification.json').read_text()),claims=dict(Normandy=proof.get('stability',{}).get('root')=='MapNOR01',restored=False,stable=proof.get('stability',{}).get('elapsed_seconds',0)>=30,Switch_equivalence=False),provenance='PARTIAL_DIAGNOSTIC; inherited objects preserved by hash, not globally accredited',disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('/mnt/c').free,V_free=shutil.disk_usage('/mnt/v').free,linux_free=shutil.disk_usage('/').free))
(O/'closure-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
P=W/'out/t1966-thor-1g-continuation';P.mkdir(parents=True,exist_ok=True)
for p in O.glob('*.json'):shutil.copyfile(p,P/p.name)
print(json.dumps(dict(returncode=result['returncode'],queue=queue,claims=result['claims']),indent=2))
