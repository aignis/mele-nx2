from pathlib import Path
import json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3161-joint-build';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();j=lambda p:json.loads(Path(p).read_text());old=j(R/'out/t3161-build/handoff.json');new=j(O/'objects.json');rows=[]
for directory,names in [(O,['backend.cpp.o','t3161_joint.o','lift_threads.o']),(R/'out/t3161-build',['lift_session.o','lift_profile_integration.o'])]:
 for name in names:
  recpath=directory/(name+'.receipt.json');rec=j(recpath);src=rec['sources'][0];obj=directory/name
  rows.append(dict(member=name,path=str(obj),sha256=sha(obj),receipt=str(recpath),receipt_sha256=sha(recpath),source=src['local_path'],source_sha256=src['sha256_after']))
identity=j(R/'out/t2643/identity.json')['selected']['switch'];subs=[]
for row in rows:
 assert sha(row['path'])==row['sha256'];rec=j(row['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256'];assert all(e['git_blob_sha256']==e['sha256_before']==e['sha256_after'] for e in rec['sources']+rec['headers']);row['source_commit']=rec['sources'][0]['commit']
 name=row['member']
 if name=='t3161_joint.o':subs.append(dict(add=row['path'],sha256=row['sha256']));continue
 if name=='backend.cpp.o':
  previous=next(s for s in old['substitutions'] if s.get('member')==name);s=dict(previous);s.update(new=row['path'],new_sha256=row['sha256']);subs.append(s)
 else:
  path=next(k for k in identity if k.endswith('/'+name));assert sha(path)==identity[path];subs.append(dict(old=path,old_sha256=identity[path],new=row['path'],new_sha256=row['sha256']))
result=dict(task='T3161',status='OBJECTS_READY_CAPTURE_HOOKS_PENDING',control=old['control'],objects=rows,substitutions=subs,replace_partial_backend=True,output='joint-main.jsonl via lift_session_path',hooks=['lift_joint_begin(capture_id) at actual capture begin','lift_joint_cut(capture_id,zero_based_cut_id) next to both r0seg_frame/r0p_frame RV_FRAME paths','lift_joint_end() at final capture drain/stop; deferred until active presentation completes'],reader='python scripts/t3161/analyze_joint.py <joint-main.jsonl> <result.json>',qemu='out/t3161-joint/result.json',limits=['Capture hooks must be composed with final E3 source, not alternate ancestry','ABI T3150 retained; inherited input source-object coverage partial','Mark-inflight and ambiguous first edge remain explicitly incomplete; main intervals still report raw deltas','No final NRO, reader boot-to-exit or gameplay status legibility attested'])
(O/'handoff.json').write_text(json.dumps(result,indent=2));print('PASS five objects and receipts; final E3 cut hooks pending')
