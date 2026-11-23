import hashlib,json,pathlib
root=pathlib.Path('/mnt/v/masseffect/me1-sw2/out'); s=root/'combined-stall-nro-review-v1'; ref=root/'combined-game-nro-review-v3'
def h(p):
 x=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):x.update(b)
 return x.hexdigest()
def verify(p):
 m=json.loads((p/'review-manifest.json').read_text()); bad=[]
 for name,digest in m['artifacts'].items():
  f=p/name.replace('\\','/')
  if not f.is_file() or h(f)!=digest:bad.append(name)
 print('manifest',p.name,'count',len(m['artifacts']),'bad',bad,flush=True);return m
m=verify(s); old=verify(ref)
assert len(m['artifacts'])==920 and len(old['artifacts'])==896
b=(s/'build-id.txt').read_text().strip(); nro=s/'delivery'/'switch'/(b+'.nro'); print('id',b,'nro',h(nro),flush=True)
assert b=='ME1-STALL-959b44bcf4c5905b' and h(nro)=='72fcd3e7b4b969dbacd637f37c534ffdf368e4df497f4e27e79b539d4090903c'
for folder in ['corpus','delivery/me1']:
 files=list((s/folder).glob('*.o' if folder=='corpus' else '*')); dif=[str(f) for f in files if not (ref/folder/f.name).is_file() or h(f)!=h(ref/folder/f.name)]; print('compare',folder,len(files),'diff',dif,flush=True);assert not dif
cur=json.loads((s/'object-origins.json').read_text())['preserved_objects']; assert len(cur)==13
for name,d in cur.items(): assert h(s/'objects'/name)==d and h(ref/'objects'/name)==d
assert h(s/'libgcn_unique.a')==h(ref/'libgcn_unique.a')
link=json.loads((s/'link-manifest.json').read_text()); build=json.loads((s/'build-manifest.json').read_text()); print('link',link['status'],'cpu ABI',len(link['cpu_abi']),'files',len(link['after']['files']),'members',len(link['after']['members']),'snapshots equal',link['before']==link['after'],flush=True); print('observer',build['stall_observer'],'quota',build['quota'],'spin',build['spin_yield'],flush=True)
assert link['status']=='PASS' and link['before']==link['after'] and len(link['cpu_abi'])==468 and build['stall_observer'] and build['quota']==1000 and build['spin_yield']==0
assert not any(h(s/name.replace('\\','/'))!=digest for name,digest in m['artifacts'].items())
print('PASS',flush=True)
