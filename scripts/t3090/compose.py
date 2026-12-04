from pathlib import Path
import subprocess,json,hashlib,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3090';O.mkdir(exist_ok=True)
s=(W/'scripts/t3064/compose.py').read_text().split('producer=read(')[0].replace('t3064','t3090').replace('T3064','T3090');exec(compile(s,'compose-common','exec'))
base=read(R/'out/t3064/identity.json');selected=base['selected'].copy();cmd=base['command'].copy();handoff=read(R/'out/t3089-build/handoff.json');rows=handoff['objects'];ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';changes={};entries=0
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=read(row['receipt'])
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
  b=subprocess.check_output(G+['show',handoff['source_commit']+':'+x['git_path']]);assert hashlib.sha256(b).hexdigest()==x['git_blob_sha256'],x['git_path'];entries+=1
oldlib=handoff['substitutions'][0]['archive'];assert sha(oldlib)==selected[oldlib];lib=O/'libvideocore-t3090.a';shutil.copyfile(oldlib,lib);subprocess.run([ar,'r',str(lib),rows[0]['path']],check=True)
names=subprocess.check_output([ar,'t',oldlib],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();members=[]
for n in names:
 a=subprocess.check_output([ar,'p',oldlib,n]);b=subprocess.check_output([ar,'p',str(lib),n]);assert n=='backend.cpp.o' or a==b
 members.append(dict(name=n,old_sha256=hashlib.sha256(a).hexdigest(),new_sha256=hashlib.sha256(b).hexdigest(),changed=a!=b))
assert sum(x['changed'] for x in members)==1
sub=handoff['substitutions'][1];assert sha(sub['old'])==sub['old_sha256']==selected[sub['old']]
changes={oldlib:str(lib),sub['old']:sub['new']}
for old,new in changes.items():del selected[old];selected[new]=sha(new)
cmd=[changes.get(x,x) for x in cmd]
(O/'delta.json').write_text(json.dumps(dict(base='out/t3064/identity.json',handoff=handoff,changes=changes,members=members,verified_source_header_entries=entries,conserved_inputs=len(selected)-2),indent=2))
finish(O,cmd,selected,'T3090-present-alignment')

