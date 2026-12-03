"""Read-only inventory of historical native replay inputs; never compiles or links."""
import argparse, datetime, hashlib, json, pathlib, shutil, subprocess
p=argparse.ArgumentParser();p.add_argument('--root',default='/mnt/v/masseffect/me1-sw2');a=p.parse_args();R=pathlib.Path(a.root);O=R/'out/t2561';O.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def inventory(name):
 f=R/'out'/name
 if not f.exists():return dict(path=str(f),exists=False)
 x=json.loads(f.read_text(encoding='utf-8-sig'));return dict(path=str(f),sha256=sha(f),status=x.get('status'),data=x)
aux=inventory('t2158-native-aux/receipt.json');recipe=inventory('t2158-native-aux/link-recipe.json');closure=inventory('t2144-linux-command/result.json')
cmd=recipe.get('data',{}).get('command',[]);cwd=pathlib.Path('/home/icasula/e3-t5-f952-20261123/build');inputs=[]
for token in cmd:
 if token.endswith(('.o','.a')):
  f=pathlib.Path(token);f=f if f.is_absolute() else cwd/f
  row=dict(argument=token,path=str(f),exists=f.is_file())
  if f.is_file():row.update(bytes=f.stat().st_size,sha256=sha(f))
  inputs.append(row)
aux_objects=[]
for row in aux.get('data',{}).get('commands',[]):
 output=row.get('output',{});f=pathlib.Path(output.get('path','/nonexistent'));ok=f.is_file()
 aux_objects.append(dict(name=row.get('name'),path=str(f),exists=ok,recorded_sha256=output.get('sha256'),sha256=sha(f) if ok else None))
for row in aux_objects:row['matches_receipt']=row['exists'] and row['sha256']==row['recorded_sha256']
# Dependency lists preserve the exact consumers/layout closure; no guessed include roots.
consumers=[]
for row in closure.get('data',{}).get('commands',[]):
 consumers.append(dict(source=row.get('source'),command=row.get('command'),exit=row.get('rc',row.get('exit',row.get('returncode')))))
estimate=dict(kind='planning_budget_not_measured',rebuild_translation_units=185,time_minutes=[15,45],temporary_disk_gib=[2,4],basis='185 missing historical closure objects; no compilation benchmark available. Recovered F4 recipes may change this budget.',approval_required_before_full_build=True)
summary=dict(estimate=estimate,task='T2561',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='PREFLIGHT_ONLY_NOT_EXECUTABLE',recipe={k:v for k,v in recipe.items() if k!='data'},auxiliary_receipt={k:v for k,v in aux.items() if k!='data'},closure_status=closure.get('status'),link_cwd=str(cwd),link_inputs=inputs,auxiliary_objects=aux_objects,consumers=consumers,free_bytes={str(f):shutil.disk_usage(f).free for f in [R,pathlib.Path('/')]},missing_inputs=sum(not x['exists'] for x in inputs),present_input_bytes=sum(x.get('bytes',0) for x in inputs),limits=['Historical hashes only: no F4 source-to-object equivalence established.','Historical closure was BLOCKED_LINK; recipe was never executed.','Full compile not run; await recovered recipes and approval.','Retain WindowSDL, identity MemoryManager/null guest base, Vulkan readback and E1 hooks.','No tests repeated; no NRO or FTP.'])
(O/'preflight.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:summary[k] for k in ['status','missing_inputs','present_input_bytes','free_bytes']}));print('auxiliary objects matching receipt',sum(x['matches_receipt'] for x in aux_objects),'/',len(aux_objects))
