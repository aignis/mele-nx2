"""Link the Thor candidate against the immutable accepted T2592 CPU base."""
from pathlib import Path
import hashlib,json,subprocess,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2850';D=O/'thor';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=D/'receipt.json';r=json.loads(p.read_text());assert r['status']=='LTO_CODEGEN_PASS_FINAL_LINK_PENDING'
recipe=json.loads((R/'out/t2592-thor-01/recipe.json').read_text());base=R/'out/t2592-thor-01/thor.elf';assert sha(base)==recipe['on_sha256']
normal=json.loads((O/'normal-reconstruction.json').read_text());old={json.loads(Path(x['original_receipt']).read_text())['object']['path'] for x in normal['rows']}
selected=json.loads((R/'out/t2438-f4-thor/identity.json').read_text())['selected']['thor'];selected={recipe['on']['replacements'].get(k,k):v for k,v in selected.items()}
for k in recipe['on']['replacements'].values():selected[k]=sha(k)
for path,h in selected.items():assert sha(path)==h,path
cmd=[];added=False
for arg in recipe['on']['link']:
 if arg in old:
  if not added:cmd.append(r['native_object']);added=True
 else:cmd.append(arg.replace(str(R/'out/t2592-thor-01/thor.map'),str(D/'thor.map')).replace(str(base),str(D/'thor.elf')))
assert len(old)==4 and all(x in recipe['on']['link'] for x in old)
r.update(link_command=cmd,base_binary=str(base),base_binary_sha256=sha(base),inherited_selected=selected)
try:
 with (D/'link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
 loads={x[5:].strip() for x in (D/'thor.map').read_text().splitlines() if x.startswith('LOAD ')}
 assert r['native_object'] in loads and not old.intersection(loads)
 for path,h in selected.items():
  if path not in old:assert path in loads and sha(path)==h,path
 for x in r['objects']:
  dest=D/'ir'/Path(x['path']).name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(x['path'],dest);x['persistent_path']=str(dest);assert sha(dest)==x['sha256']
 for x in r['ltrans']:
  dest=D/'codegen'/Path(x['path']).name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(x['path'],dest);x['persistent_path']=str(dest);assert sha(dest)==x['sha256']
 r.update(status='THOR_LINKED_NOT_RUN_SWITCH_PENDING',binary=str(D/'thor.elf'),binary_sha256=sha(D/'thor.elf'),map_sha256=sha(D/'thor.map'))
except Exception as exc:r.update(status='BLOCKED_FINAL_LINK',error=str(exc))
p.write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r.get('error',''),flush=True)
