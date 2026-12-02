import json,re,subprocess,hashlib,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1950-publication'
exec((O/'sources.py').read_text().split('\nrows=[]\n')[0].replace("'source-index'","'renderer-complete-index'"))
ref='revision/t1950-runtime-docs';parent=git(R,'rev-parse',ref).decode().strip();existing={}
for l in git(R,'ls-tree','-r',parent).decode().splitlines():
 info,name=l.split('\t',1);existing[name]=info.split()[2]
gpu=json.loads((R/'out/124-terminal-fixed/candidate-inputs/gpu/receipt.json').read_text());baseline=json.loads((R/'out/133-savedata-names-prepared/receipt.json').read_text());archive=next(h for p,h in baseline['effective_archives'].items() if 'libshadps4_videocore' in p);assert archive==gpu['archive_sha256']
paths=list(dict.fromkeys(t[2:] for o in gpu['objects'] for t in o['command'] if t.startswith('-I') and t.endswith('/source')));roots=[(Path(s),'renderer133/command-source-layers/'+str(i).zfill(2)) for i,s in enumerate(paths)];roots.append((Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree'),'renderer133/base-t964'))
allowed={'.c','.h','.cpp','.hpp','.cc','.inc','.inl','.S','.s','.in','.mm','.proto','.comp','.vert','.frag','.geom','.glsl','.py','.sh','.json','.md','.txt','.cmake','.patch'};files={};pending={};records=[];excluded=[]
for base,target in roots:
 if not base.exists():excluded.append(dict(path=str(base),reason='Unavailable layer named by historical command'));continue
 for p in sorted(base.rglob('*')):
  if not p.is_file():continue
  name=target+'/'+str(p.relative_to(base))
  if p.suffix not in allowed:continue
  b=p.read_bytes();oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
  if existing.get(name)==oid:continue
  x=assess(oid,b)
  if x['signals'] and not ('format-inl.h' in name and x['signals']==['large embedded byte array']):excluded.append(dict(path=name,origin=str(p),reason=x['signals']));continue
  files[name]=oid;pending[oid]=b;records.append(dict(path=name,origin=str(p),sha256=x['sha256'],bytes=len(b)))
# Import every new blob in one native Git call, preserving its exact bytes.
temp=Path('/tmp/me1-build/t1950/renderer-inputs');temp.mkdir(parents=True,exist_ok=True);names=[];oids=[]
for oid,b in pending.items():
 p=temp/oid;p.write_bytes(b);names.append(str(p));oids.append(oid)
if names:assert git(R,'hash-object','-w','--stdin-paths',input=('\n'.join(names)+'\n').encode()).decode().splitlines()==oids
meta=dict(task='T1950',renderer_archive_receipt_equality=True,archive_sha256=archive,source_layers=[dict(order=i,path=p,snapshot='renderer133/command-source-layers/'+str(i).zfill(2)) for i,p in enumerate(paths)],commands=gpu['objects'],added_files=records,excluded=excluded,limits=['Receipt-to-receipt archive identity only; not a new binary hash run','All 13 available source include layers captured with original order; upstream generic host shader sources/templates included','Inherited archive members and source-to-object bindings are not globally accredited; no rebuild performed'])
files['renderer133/COMPLETE-LAYER-PROVENANCE.json']=git(R,'hash-object','-w','--stdin',input=json.dumps(meta,indent=2).encode()).decode().strip();c=commit(R,files,ref,'T1950 complete recorded renderer source layer chain and host shader inputs',parent=parent);(O/'renderer-complete-plan.json').write_text(json.dumps(dict(commit=c,parent=parent,files=len(files),excluded=excluded),indent=2));(O/'renderer-complete-manifest.json').write_text(json.dumps(meta,indent=2));print(c,'added',len(files),'excluded',len(excluded))
