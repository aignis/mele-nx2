"""Bind banked delta and selected-member dependencies without repeating the bank."""
import pathlib,json,subprocess,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2170-f2';G=['git','--git-dir='+str(R/'.git')];read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=read(W/'metadata/t2162/verification.json');recipe=read(O/'recipe.json');base=read(W/'metadata/tasks/T2161/receipt.json');delta=v['delta']
changed=subprocess.check_output(G+['diff','fe2ed5e6',recipe['source_commit'],'--name-only','--','renderer'],text=True).splitlines();assert changed==delta
assert not subprocess.check_output(G+['diff',v['source_commit'],recipe['source_commit'],'--',*delta])
assert read(W/'metadata/t2162/bank.json')==v['bank'] and v['bank']['status']=='PASS' and v['bank']['queries']==19200
hashes={u['sha256']:u['member'] for u in base['members']};observed={}
for task in ['t2068-f2','t2098-f2','t2095-fetch-parser','t2142-f2','t2147-f2','t2152-f2','t2161-f2']:
 for p in (R/'out'/task).glob('*.receipt.json'):
  x=read(p);h=x.get('object',{}).get('sha256')
  if h not in hashes:continue
  hits=[y['git_path'] for y in x['sources']+x['headers'] if y.get('git_path') in delta]
  if hits:observed.setdefault(hashes[h],set()).update(hits)
rows=read(R/'out/t1958-rebuild/final-unit-results.json')['units'];historical={x['member'] for x in rows if x['group']=='renderer' and any(d.endswith('/video_core/renderer_vulkan/vk_rasterizer.h') for d in x['compiler_dependency_paths'])}
external=read(R/'out/t2161-f2/src__video_core__amdgpu__liverpool.cpp.o.dependencies.json');assert any(k.endswith('/video_core/renderer_vulkan/vk_rasterizer.h') for k in external)
observed.setdefault('src__video_core__amdgpu__liverpool.cpp.o',set()).add(delta[0])
assert set(observed)==historical=={u['unit'] for u in recipe['units']}=={u['member'] for u in v['objects']}
assert not subprocess.check_output(G+['diff','fe2ed5e6',recipe['source_commit'],'--','renderer/base133/base/sirit'])
a=dict(task='T2170',delta=delta,affected_members={n:sorted(p) for n,p in observed.items()},closure=len(observed),liverpool_previous_external_header={k:h for k,h in external.items() if k.endswith('/video_core/renderer_vulkan/vk_rasterizer.h')},liverpool_resolution='rebuild uses canonical frozen overlay instead of previous external header',banked_delta_identical=True,reused_bank=v['bank'],sirit_contract='metadata/tasks/T2167/receipt.json; headers and producers unchanged, new consumers checked by generated receipts',limits=['Delta equivalence only: integrated BucketEntry changes from T2161 deliberately retained.','No repeated bank or global graphics PASS.'])
(O/'closure.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a,indent=2))
