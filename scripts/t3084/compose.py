from pathlib import Path
import subprocess,json,hashlib,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3084';O.mkdir(exist_ok=True)
# Reuse established clean link, normalization and NRO validation implementation.
s=(W/'scripts/t3064/compose.py').read_text().split('producer=read(')[0].replace('t3064','t3084').replace('T3064','T3084');exec(compile(s,'compose-common','exec'))
base=read(R/'out/t3049/identity.json');selected=base['selected'].copy();cmd=base['command'].copy();rows=read(R/'out/t3080/objects.json')['objects']+read(R/'out/t3082/objects.json')['objects'];changes={};ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
oldlib=next(p for p in selected if 'libvideocore-' in p);lib=O/'libvideocore-t3084.a';assert sha(oldlib)==selected[oldlib];shutil.copyfile(oldlib,lib);members=[]
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=read(row['receipt'])
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
  b=subprocess.check_output(G+['show',C+':'+x['git_path']]);assert hashlib.sha256(b).hexdigest()==x['git_blob_sha256'],x['git_path']
 if row['member'] in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']:subprocess.run([ar,'r',str(lib),row['path']],check=True)
 else:
  old=next(p for p in selected if p.endswith('/'+row['member']));changes[old]=row['path']
names=subprocess.check_output([ar,'t',oldlib],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()
for n in names:
 a=subprocess.check_output([ar,'p',oldlib,n]);b=subprocess.check_output([ar,'p',str(lib),n]);assert n in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o'] or a==b
 members.append(dict(name=n,old_sha256=hashlib.sha256(a).hexdigest(),new_sha256=hashlib.sha256(b).hexdigest(),changed=a!=b))
changes[oldlib]=str(lib)
for old,new in changes.items():assert sha(old)==selected[old];del selected[old];selected[new]=sha(new)
cmd=[changes.get(p,p) for p in cmd];(O/'delta.json').write_text(json.dumps(dict(rows=rows,changes=changes,members=members,base='out/t3049/identity.json',coverage='PARTIAL_DIAGNOSTIC; inherited conserved by hash only'),indent=2));finish(O,cmd,selected,'T3084-manual-capture')
