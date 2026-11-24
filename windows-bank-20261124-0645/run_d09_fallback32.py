from pathlib import Path
import subprocess,os,json,hashlib,csv,time,re
p=Path(__file__).resolve().parent;out=p/'d09-fallback32';aa=p/'aa-e2-verified'
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
original=h(p/'bank_control.exe');assert original=='93010940f0ae48c192c1ff52b63fa62970c70ebf14b3cedb73d2873b42f8b359'
exe=h(p/'bank_d09_flag.exe');lib=Path(r'C:\Users\halco\e2-gcn-windows-20261124\build\gcn_recompiler.lib');assert h(lib)=='447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d'
results=[];comparisons=[]
def compare(a,b,label):
 ma=list(csv.DictReader((a/'resources.tsv').open(),delimiter='\t'));mb=list(csv.DictReader((b/'resources.tsv').open(),delimiter='\t'));assert ma==mb,'resource identities differ'
 rows=[]
 for m in ma:
  x=(a/m['file']).read_bytes();y=(b/m['file']).read_bytes();assert len(x)==len(y)==int(m['bytes'])
  first=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),None) if x!=y else None
  rows.append(dict(m,comparison=label,different_bytes=sum(u!=v for u,v in zip(x,y)) if first is not None else 0,first_difference_offset=first,first_normal=x[first] if first is not None else None,first_variant=y[first] if first is not None else None,sha256_left=hashlib.sha256(x).hexdigest(),sha256_right=hashlib.sha256(y).hexdigest(),coverage_fraction=1.0))
 comparisons.extend(rows);(out/'comparisons.json').write_text(json.dumps(comparisons,indent=2));return rows
def bindings(d):return [x for x in (d/'stdout.log').read_text().splitlines() if x.startswith(('E3_BIND ','E3_DETILE_STRIPE '))]
for target,repeat in [(-1,'control'),(9,'A'),(9,'B')]:
 for stop in [9,10,11]:
  d=out/f'{repeat}-stop{stop}';d.mkdir()
  env=dict(os.environ,VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',__GL_SHADER_DISK_CACHE='0',__GL_SHADER_DISK_CACHE_PATH=str(d/'driver-cache'));env.pop('E3_OMIT_GUEST_BYTE',None)
  (d/'driver-cache').mkdir();cmd=[str(p/'bank_d09_flag.exe'),str(p/'generic-flip_001.me1cap'),str(target),str(stop)];t=time.monotonic()
  r=subprocess.run(cmd,cwd=d,env=env,capture_output=True,text=True,timeout=90);(d/'stdout.log').write_text(r.stdout);(d/'stderr.log').write_text(r.stderr);log=r.stdout+r.stderr
  row=dict(target=target,repeat=repeat,stop=stop,command=cmd,environment={k:env[k] for k in ['VK_INSTANCE_LAYERS','__GL_SHADER_DISK_CACHE','__GL_SHADER_DISK_CACHE_PATH']},seconds=time.monotonic()-t,exit_code=r.returncode,executable_sha256=exe,library_sha256=h(lib),device=[l for l in log.splitlines() if l.startswith('E3_DEVICE')]);results.append(row);(out/'results.json').write_text(json.dumps(results,indent=2));print(target,repeat,stop,r.returncode,round(row['seconds'],2),flush=True)
  assert r.returncode==0 and 'E3_COMPLETE' in log and 'subgroup=32' in log,'invalid execution'
  assert all(k not in log for k in ['VUID-','Validation Error','UNRESOLVED','UNBOUND','E3_EXCEPTION'])
  vals=list(d.glob('val-d*.log'));assert len(vals)==12 and not any(f.stat().st_size for f in vals)
  assert h(p/'bank_d09_flag.exe')==exe and h(p/'bank_control.exe')==original
  if target==-1:
   for old_repeat in ['A','B']:
    old=aa/f'{old_repeat}-stop{stop}';rr=compare(old,d,f'control-vs-AA{old_repeat}-stop{stop}');assert not any(x['different_bytes'] for x in rr),'CONTROL DIVERGED: stop attribution'
    assert all(h(f)==h(old/f.name) for f in d.glob('module-d*.spv')),'control modules differ'
    assert bindings(old)==bindings(d),'control alias/initialization stripes differ'
  else:
   normal=out/f'control-stop{stop}';assert bindings(normal)==bindings(d)
   changed=[i for i in range(12) if h(d/f'module-d{i}.spv')!=h(normal/f'module-d{i}.spv')];assert all(i==9 for i in changed),'untargeted module changed';row['changed_modules']=changed
   rr=compare(normal,d,f'fallback{repeat}-vs-normal-stop{stop}');print('diffs',[(x['file'],x['different_bytes'],x['first_difference_offset']) for x in rr if x['different_bytes']],flush=True)
   if repeat=='B':
    first=out/f'A-stop{stop}';rr=compare(first,d,f'fallback-repeat-stop{stop}');assert not any(x['different_bytes'] for x in rr),'variant repeat diverged';assert all(h(f)==h(first/f.name) for f in d.glob('module-d*.spv'))
  row.update(spirv_validations=12,vulkan_errors=0,full_resources=True);(out/'results.json').write_text(json.dumps(results,indent=2))
print('COMPLETE',flush=True)
