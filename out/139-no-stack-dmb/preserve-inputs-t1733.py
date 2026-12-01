from pathlib import Path
import json,datetime,subprocess,hashlib,shutil
root=Path('/mnt/v/masseffect/me1-sw2')
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=root/'out'/folder
 manifest=json.loads((od/'base-133-manifest.json').read_text('utf-8-sig'))
 li=od/'link-inputs'/'archives'
 li.mkdir(exist_ok=True,parents=True)
 saved=[]
 for i,(p,want) in enumerate(manifest['effective_archives_14'].items()):
  src=Path(p); dst=li/(str(i)+'-'+src.name)
  if not dst.exists(): shutil.copy2(src,dst)
  got=hashlib.sha256(dst.read_bytes()).hexdigest()
  assert got==want
  saved.append({'original':p,'preserved':str(dst),'sha256':got})
 (od/'link-inputs'/'preserved-archives.json').write_text(json.dumps(saved,indent=2))
 print(folder,'14 archives preserved',flush=True)
