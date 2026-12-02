import json,urllib.request,concurrent.futures,hashlib,pathlib
root=pathlib.Path(__file__).parent
def get(url):
 return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'T1875-audit'}),timeout=25).read()
def one(repo):
 try:
  meta=json.loads(get('https://api.github.com/repos/'+repo)); branch=meta['default_branch']
  tree=json.loads(get('https://api.github.com/repos/'+repo+'/git/trees/'+branch+'?recursive=1'))
  paths=[x['path'] for x in tree['tree'] if x['type']=='blob' and ('sema' in x['path'].lower() or ('fpPS4' in repo and 'sys_kernel' in x['path']))]
  result={'repository':repo,'commit':tree['sha'],'truncated':tree.get('truncated'),'candidates':paths,'files':[]}
  for path in paths[:12]:
   if not path.endswith(('.cpp','.h','.rs','.pas')):continue
   data=get('https://raw.githubusercontent.com/'+repo+'/'+tree['sha']+'/'+path)
   dst=repo.split('/')[-1]+'-'+path.replace('/','_');(root/dst).write_bytes(data)
   result['files'].append({'path':path,'saved':dst,'sha256':hashlib.sha256(data).hexdigest(),'url':'https://github.com/'+repo+'/blob/'+tree['sha']+'/'+path})
  return result
 except Exception as e:return {'repository':repo,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:r=list(pool.map(one,['shadps4-emu/shadPS4','obhq/obliteration','red-prig/fpPS4','InoriRus/Kyty']))
(root/'upstream.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
