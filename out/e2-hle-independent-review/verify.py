import hashlib,json,pathlib
root=pathlib.Path('/mnt/v/masseffect/me1-sw2/out'); s=root/'combined-hle-stall-review-v1'; ref=root/'combined-game-nro-review-v3'; stall=root/'combined-stall-nro-review-v1'
def h(p):
 x=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):x.update(b)
 return x.hexdigest()
def verify(p,expected):
 m=json.loads((p/'review-manifest.json').read_text()); bad=[]
 for name,digest in m['artifacts'].items():
  f=p/name.replace('\\','/')
  if not f.is_file() or h(f)!=digest:bad.append(name)
 print('manifest',p.name,'count',len(m['artifacts']),'bad',bad,flush=True);assert not bad and len(m['artifacts'])==expected
verify(s,998);verify(ref,896);verify(stall,920)
b=(s/'build-id.txt').read_text().strip();nro=s/'delivery'/'switch'/(b+'.nro');print('id',b,'nro',h(nro),flush=True);assert h(nro)=='c577476f8a7a1d46ab067ea255c2587be632521ef2b0fd8cea6d6dd4fee22859'
for folder in ['corpus','delivery/me1']:
 files=list((s/folder).glob('*.o' if folder=='corpus' else '*'));dif=[str(f) for f in files if not (ref/folder/f.name).is_file() or h(f)!=h(ref/folder/f.name)];print(folder,len(files),'diff',dif,flush=True);assert not dif
cur=json.loads((s/'object-origins.json').read_text())['preserved_objects'];assert len(cur)==13
for name,d in cur.items():assert h(s/'objects'/name)==d and h(ref/'objects'/name)==d
assert h(s/'libgcn_unique.a')==h(ref/'libgcn_unique.a')
l=json.loads((s/'link-manifest.json').read_text());bld=json.loads((s/'build-manifest.json').read_text());print('link',l['status'],'cpu',len(l['cpu_abi']),'files',len(l['after']['files']),'members',len(l['after']['members']),'snapshots',l['before']==l['after'],'observers',bld['stall_observer'],bld['hle_observer'],'quota',bld['quota'],'spin',bld['spin_yield'],flush=True);assert l['status']=='PASS' and l['before']==l['after'] and len(l['cpu_abi'])==468 and bld['stall_observer'] and bld['hle_observer'] and bld['quota']==1000 and bld['spin_yield']==0
im=json.loads((s/'hle-import-map.json').read_text());assert im['build_id']==b and im['elf_sha256']==h(s/'candidate.elf')
for rel,d in im['metadata'].items():assert h(s/'hle-imports'/pathlib.Path(rel).name)==d
symbols=[]
for line in (s/'hle-imports/elf-symbols.txt').read_text().splitlines():
 a=line.split()
 if len(a)==3 and a[2].startswith('_shim_'):symbols.append({'elf_address':'0x'+a[0],'kind':a[1],'symbol':a[2]})
assert symbols==im['native_shims']; print('import-map files',len(im['metadata']),'shim entries',len(symbols),flush=True)
print('PASS',flush=True)
