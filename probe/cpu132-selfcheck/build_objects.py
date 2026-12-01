"""Build changed objects only; NRO requires review; never links or uploads. Run with Windows Python."""
import hashlib,json,subprocess,shutil,datetime
from pathlib import Path
repo=Path(__file__).resolve().parents[2]
out=Path('V:/masseffect/me1-sw2/out/cpu132-selfcheck-fix')
sha=lambda b:hashlib.sha256(b).hexdigest()
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
prior=json.loads((out/"compose-recipe.json").read_text()) if (out/"compose-recipe.json").exists() else {}
sources=[]
for src in sorted(Path(__file__).parent.iterdir()):
 if not src.is_file():continue
 rel=src.relative_to(repo).as_posix()
 blob=subprocess.check_output(['git','-C',str(repo),'show',commit+':'+rel])
 data=src.read_bytes()
 if data!=blob:raise SystemExit('Source differs from declared commit: '+rel)
 dst=out/'source'/src.name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
 sources.append(dict(path=rel,sha256=sha(data),blob_sha256=sha(blob)))
base=json.loads(Path('V:/masseffect/me1-sw2/out/132-cpu-memory-probe/compose-recipe.json').read_text())
cmd=base['compile_command'].copy()
# Keep reference flags/toolchain; prioritize versioned source directory for local includes.
cmd[1:1]=['-I/mnt/v/masseffect/me1-sw2/out/cpu132-selfcheck-fix/source','-I/opt/devkitpro/libnx/include']
subprocess.run(['wsl','-d','Ubuntu','--','mkdir','-p','/tmp/me1-build/t1659/objects'],check=True)
objects=[]
for name in ['probe132','main132']:
 # probe132 does not include workflow.h. Reuse its exact prior object only when
 # both its source and local copy header are byte-identical to prior receipt.
 if name=='probe132' and prior:
  old={Path(x['path']).name:x['sha256'] for x in prior.get('sources',[])}
  current={Path(x['path']).name:x['sha256'] for x in sources}
  saved=next((x for x in prior.get('objects',[]) if x['name']==name+'.o'),None)
  obj=out/(name+'.o')
  if saved and all(old.get(f)==current.get(f) for f in ['probe132.cpp','copy132.h']) and sha(obj.read_bytes())==saved['sha256']:
   inherited=saved.copy();inherited.update(provenance='INHERITED_BY_HASH_NOT_REACCREDITED',inherited_commit=prior['commit']);objects.append(inherited);continue
 c=cmd.copy();c[c.index('-c')+1]='/mnt/v/masseffect/me1-sw2/out/cpu132-selfcheck-fix/source/'+name+'.cpp';c[c.index('-o')+1]='/tmp/me1-build/t1659/objects/'+name+'.o'
 if '-MF' in c:c[c.index('-MF')+1]='/tmp/me1-build/t1659/objects/'+name+'.d'
 with (out/(name+'-compile.log')).open('wb') as log:
  subprocess.run(['wsl','-d','Ubuntu','--']+c,stdout=log,stderr=log,check=True)
 subprocess.run(['wsl','-d','Ubuntu','--','cp','/tmp/me1-build/t1659/objects/'+name+'.o','/mnt/v/masseffect/me1-sw2/out/cpu132-selfcheck-fix/'+name+'.o'],check=True)
 data=(out/(name+'.o')).read_bytes();objects.append(dict(name=name+'.o',sha256=sha(data),bytes=len(data),command=c))
for item in sources:
 data=(repo/item['path']).read_bytes()
 if sha(data)!=item['sha256']:raise SystemExit('Source changed during build')
receipt=dict(task='T1659 (autocomprobacion de sonda)',timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),commit=commit,source_root=str(out/'source'),sources=sources,objects=objects,status='OBJECTS_ONLY_PENDING_DESIGN_AND_PATCH_REVIEW',nro_built=False,uploaded=False,off_default=True,driver_reference=base.get('driver_reference'),policy='Cooperative 45 s deadline only; no hard bound for external blocking; no _Exit or concurrent destruction; not approved for delivery')
(out/'compose-recipe.json').write_text(json.dumps(receipt,indent=2)+'\n')
receipt['tests']={'status':'PENDING_HOST_RUN','scope':'real POSIX journal/marker; mocked backend and display; real Vulkan/SD/GSV/buttons require console'}
receipt['research']='out/cpu132-selfcheck-fix/display-timeout-analysis.txt'
receipt['nro_gate']='Review required; no NRO or FTP authorized'
(out/'compose-recipe.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS source/blob identity; changed Switch object compiled, unchanged object inherited by hash; no NRO')
