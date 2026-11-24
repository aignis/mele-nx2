from pathlib import Path
import subprocess,os,signal,time,json,hashlib,csv,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=Path(__file__).resolve().parent;b=p.parent/'bankfix-20261124-0556'
results=[];comparisons=[]
def digest(q):return hashlib.sha256(q.read_bytes()).hexdigest()
def compare(a,d,tag):
 ma=list(csv.DictReader((a/'resources.tsv').open(),delimiter='\t'));md=list(csv.DictReader((d/'resources.tsv').open(),delimiter='\t'))
 assert ma==md,'resource identity mismatch'
 rows=[]
 for m in ma:
  x=(a/m['file']).read_bytes();y=(d/m['file']).read_bytes();assert len(x)==len(y)==int(m['bytes'])
  first=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),None) if x!=y else None
  rows.append(dict(m,comparison=tag,sha256_normal=hashlib.sha256(x).hexdigest(),sha256_variant=hashlib.sha256(y).hexdigest(),different_bytes=sum(u!=v for u,v in zip(x,y)) if x!=y else 0,first_difference_offset=first,first_normal=x[first] if first is not None else None,first_variant=y[first] if first is not None else None))
 comparisons.extend(rows);(p/'comparisons.json').write_text(json.dumps(comparisons,indent=2));return rows
for target,stops in [(-1,[9,10,11]),(9,[9,10,11]),(10,[10,11])]:
 for stop in stops:
  d=p/f'target{target}-stop{stop}';d.mkdir()
  env=dict(os.environ,MESA_SHADER_CACHE_DISABLE='true',LP_NUM_THREADS='1',LP_NATIVE_VECTOR_WIDTH='256',VK_LAYER_PATH=str(b/'validation-layer/usr/share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(b/'validation-layer/usr/lib/x86_64-linux-gnu'),VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation');env.pop('E3_OMIT_GUEST_BYTE',None)
  cmd=[str(p/'bank-control-v3'),'/home/icasula/e3-t5-f952-20261123/capture/generic-flip_001.me1cap',str(target),str(stop)]
  start=time.monotonic();proc=subprocess.Popen(cmd,cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);timed=False
  try:o,e=proc.communicate(timeout=55)
  except subprocess.TimeoutExpired:
   timed=True;os.killpg(proc.pid,signal.SIGTERM)
   try:o,e=proc.communicate(timeout=4)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);o,e=proc.communicate()
  (d/'stdout.log').write_bytes(o);(d/'stderr.log').write_bytes(e)
  log=(o+e).decode(errors='replace');errors=[l for l in log.splitlines() if any(k in l for k in ['VUID-','Validation Error','UNRESOLVED','UNBOUND','E3_EXCEPTION'])]
  vals=list(d.glob('val-d*.log'));row=dict(target=target,stop=stop,exit_code=proc.returncode,timeout=timed,seconds=time.monotonic()-start,command=cmd,environment={k:env[k] for k in ['MESA_SHADER_CACHE_DISABLE','LP_NUM_THREADS','LP_NATIVE_VECTOR_WIDTH','VK_LAYER_PATH','LD_LIBRARY_PATH','VK_INSTANCE_LAYERS']},validation_errors=errors,validated_modules=len(vals),device=[l for l in log.splitlines() if l.startswith('E3_DEVICE')],completion='E3_COMPLETE' in log)
  results.append(row);(p/'results.json').write_text(json.dumps(results,indent=2));print(target,stop,proc.returncode,round(row['seconds'],2),flush=True)
  if proc.returncode or errors or len(vals)!=12 or any(q.stat().st_size for q in vals) or not row['completion']:raise SystemExit('invalid execution; stop attribution')
  if target==-1:
   for repeat in ['A','B']:
    a=b/f'normal-v3-{repeat}-stop{stop}';r=compare(a,d,f'control-{repeat}-stop{stop}')
    assert not any(x['different_bytes'] for x in r),'CONTROL DIVERGED; STOP ATTRIBUTION'
    assert all(digest(q)==digest(a/q.name) for q in d.glob('module-d*.spv')),'CONTROL MODULE DIVERGED'
  else:
   a=p/f'target-1-stop{stop}';r=compare(a,d,f'target{target}-stop{stop}')
   changed=[i for i in range(12) if digest(d/f'module-d{i}.spv')!=digest(a/f'module-d{i}.spv')]
   row['changed_modules']=changed;assert changed==[target],changed
   (p/'results.json').write_text(json.dumps(results,indent=2));print('different resources',[(x['file'],x['different_bytes'],x['first_difference_offset']) for x in r if x['different_bytes']],flush=True)
print('DONE',flush=True)
