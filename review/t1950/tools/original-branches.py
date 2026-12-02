import subprocess,json,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1950-publication'
exec((O/'audit.py').read_text().split('rows=[];data=')[0]);data=json.loads((R/'out/t1947-publication/remote-differences.json').read_text());result=[]
for repo in data:
 if not repo['different']:continue
 p=repo['path'];hashes=list(set(repo['remote_heads'].values()));check=subprocess.run(['git','-c','safe.directory=*','-C',p,'cat-file','--batch-check=%(objectname) %(objecttype)'],input=('\n'.join(hashes)+'\n').encode(),capture_output=True,check=True).stdout.decode().splitlines();known=[h for h,line in zip(hashes,check) if line.endswith(' commit')]
 ref_objects={};allobjects={}
 for d in repo['different']:
  args=[d['local'],*['^'+h for h in known]];lines=git(p,'rev-list','--objects',*args).decode().splitlines();ref_objects[d['ref']]=lines
  for l in lines:
   oid,_,name=l.partition(' ');allobjects.setdefault(oid,name)
 # Inspect headers first; never load excluded binary or very large objects.
 headers={}
 if allobjects:
  out=subprocess.run(['git','-c','safe.directory=*','-C',p,'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)'],input=('\n'.join(allobjects)+'\n').encode(),capture_output=True,check=True).stdout.decode().splitlines()
  headers={a[0]:(a[1],int(a[2])) for a in map(str.split,out)}
 preexcluded={}
 for oid,(typ,size) in headers.items():
  path=allobjects[oid]
  if typ=='blob' and (size>4_000_000 or re.search(r'(?:^|/)(?:code_\d+|imports_gen|dispatch_gen|objects_gen|shims_gen|import_ids|import_map|import_names)(?:\.|/)|\.(?:nro|elf|o|a|bin|ps4sav|sfo|png|jpg|zip|7z|exe|dll|so)$',path,re.I)):preexcluded[oid]='binary/generated or large new object'
 need=[oid for oid,(typ,size) in headers.items() if typ in ['blob','commit','tag'] and oid not in preexcluded and oid not in cache]
 content=batch(p,need) if need else {};audit={}
 for oid,(typ,size) in headers.items():
  path=allobjects[oid];reasons=[]
  if oid in preexcluded:reasons=[preexcluded[oid]]
  elif typ in ['blob','commit','tag']:
   x=cache.get(oid) or assess(oid,content[oid][1]);reasons=list(x['signals'])
   if oid in content:
    b=content[oid][1]
    if typ=='blob' and path.endswith('.json') and re.search(rb'"(?:raw_rel32|original_bytes|guest_bytes|machine_code|disassembly|raw_instructions|insn_bytes)"\s*:',b):reasons.append('mixed raw guest encoding/table in JSON')
   if ('format-inl.h' in path or path=='pkg/runtime/core/recomp_runtime.c') and reasons==['large embedded byte array']:reasons=[]
  audit[oid]=dict(oid=oid,type=typ,path=path,bytes=size,reasons=reasons)
 for d in repo['different']:
  objects=[audit[l.split()[0]] for l in ref_objects[d['ref']]];bad=[x for x in objects if x['reasons']];hold='t1900' in d['ref']
  result.append(dict(repository=p,ref=d['ref'],commit=d['local'],objects=len(objects),new_blob_count=sum(x['type']=='blob' for x in objects),exclusions=bad,publication_hold=hold,safe=not bad and not hold,new_history_empty=not bool(objects)))
 (O/'original-branches-audit.json').write_text(json.dumps(result,indent=2));cachefile.write_text(json.dumps(cache,indent=2))
 print(p,'audited',len(allobjects),'objects',flush=True)
print('safe',[(r['repository'],r['ref'],r['new_blob_count']) for r in result if r['safe']]);print('excluded branches',sum(not r['safe'] for r in result))
