"""Build an isolated F4 Thor OFF/ON pair; no device access and no NRO.
Linux: python3 scripts/t2629/thor.py ARTIFACT_ROOT NEW_OUTPUT COMMIT --source-repo ARTIFACT_ROOT
Use --link after inspecting recipe.json; otherwise only compile the three small objects.
"""
import argparse,hashlib,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('artifacts',type=Path);p.add_argument('out',type=Path);p.add_argument('commit');p.add_argument('--source-repo',type=Path,required=True);p.add_argument('--link',action='store_true');a=p.parse_args()
r=Path(__file__).resolve().parents[2];a.out.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=a.artifacts/'out/t2438-f4-thor';identity=json.loads((base/'identity.json').read_text());command=identity['commands']['thor']
assert sha(base/'thor.elf')=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
for path,h in identity['selected']['thor'].items():assert sha(path)==h,path
entries={'sw_trampoline.o':'runtime/switch/source/sw_trampoline.S','dispatch_guest.o':'runtime/bare/dispatch_guest.S','guest_context_asm.o':'runtime/bare/guest_context.S'}
recipe=dict(task='T2629',commit=a.commit,baseline_sha256=sha(base/'thor.elf'),source_repo=str(a.source_repo),source_root=str(r),modes={},limits=['Only bridge context getter expansion changes. No T2592 math IDs or corpus changes.','No performance claim; compare equivalent typed Normandy restoration with fixed clocks, same child TID, OFF/ON alternating 3x60s or the existing eight-pair protocol. Record clocks, dispersion, warmup and semantic proof before/after.','Inherited F4 objects are preserved by hash; source-to-object provenance is not newly accredited.'])
for mode in (0,1):
 dest=a.out/('on' if mode else 'off');dest.mkdir();changes={};compiles=[]
 for obj,rel in entries.items():
  old=next(x for x in command if Path(x).name==obj);target=dest/obj;dep=dest/(obj+'.d')
  raw=['aarch64-linux-gnu-gcc','-g','-O2','-falign-functions=16','-pthread',f'-DLIFT_INLINE_BRIDGE_CONTEXT={mode}','-I'+str(r/'runtime/bare')]
  if obj=='dispatch_guest.o':raw+=['-DLIFT_INDIRECT_CACHE']
  raw+=['-c',str(r/rel),'-o',str(target),'-MMD','-MF',str(dep)]
  cmd=['python3',str(r/'scripts/t1987/compile_with_receipt.py'),'--object',str(target),'--output-receipt',str(dest/(obj+'.receipt.json')),'--source-repo',str(a.source_repo),'--source-commit',a.commit,'--depfile',str(dep),'--depfile-repo-root',str(r),'--source',rel+'='+str(r/rel),'--',*raw]
  with (dest/(obj+'.build.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
  changes[old]=str(target);compiles.append(cmd)
  # OFF must preserve the exact F4 executable instructions, including relocatable bytes.
  def text(path,name):
   output=dest/name;subprocess.run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',str(path),str(output)],check=True);return output.read_bytes()
  if not mode:assert text(old,obj+'.f4.text')==text(target,obj+'.off.text'),'OFF is not F4 text: '+obj
 link=[changes.get(x,x.replace(str(base),str(dest))) for x in command]
 (dest/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(link)+' > '+shlex.quote(str(dest/'link.log'))+' 2>&1\n')
 recipe['modes'][str(mode)]=dict(compile=compiles,link=link,replacements=changes,objects={p:sha(p) for p in changes.values()})
 (a.out/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
 if a.link:
  subprocess.run(['sh',str(dest/'run-link.sh')],check=True)
  loads={line[5:].strip() for line in (dest/'thor.map').read_text().splitlines() if line.startswith('LOAD ')}
  assert set(changes.values())<=loads and not set(changes)&loads
  assert {x for x in identity['selected']['thor'] if x not in changes}<=loads
  recipe['modes'][str(mode)]['binary_sha256']=sha(dest/'thor.elf')
(a.out/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
print('PASS F4 hashes and OFF text identity; isolated OFF/ON recipe',a.out)
