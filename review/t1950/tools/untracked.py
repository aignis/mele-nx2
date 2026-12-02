import subprocess,json,re,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1950-publication'
exec((O/'runtime-docs.py').read_text().split('\n# Reference composition source tree:')[0].replace("'source-index'","'untracked-index'"))
rows=json.loads((O/'untracked-inventory.json').read_text());result=[]
for row in rows:
 raw=row['repository'].replace('\\','/');p=Path('/mnt/'+raw[0].lower()+raw[2:]);files={};excluded=[];manifest=[]
 for name in row['untracked']:
  src=p/name
  if not src.is_file():excluded.append(dict(path=name,reason='missing or changed since inventory'));continue
  if any(k in name.lower() for k in ['.sentry','/build','cmakefiles','/generated','__pycache__']) or (src.suffix not in allowed and src.name not in ['sw2_ftp','.gitattributes']):excluded.append(dict(path=name,reason='private installation state, build/generated artifact or non-source extension'));continue
  b=src.read_bytes();add(name,b,str(src)+' (untracked snapshot)')
  if name in files and p!=R:files[name]=git(p,'hash-object','-w','--stdin',input=b).decode().strip()
 metadata=dict(repository=str(p),source_state='Untracked point-in-time text snapshot, no historical compilation claim',files=manifest,excluded=excluded)
 if files:
  b=json.dumps(metadata,indent=2).encode();files['UNTRACKED-PROVENANCE.json']=git(p,'hash-object','-w','--stdin',input=b).decode().strip();ref='revision/t1950-untracked';c=commit(p,files,ref,'T1950 eligible untracked original source and review documents');result.append(dict(repository=str(p),ref=ref,commit=c,files=len(files),excluded=len(excluded)))
 (O/('untracked-'+p.name+'-audit.json')).write_text(json.dumps(metadata,indent=2))
(O/'untracked-publication-plan.json').write_text(json.dumps(result,indent=2));print(result)
