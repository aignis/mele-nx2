#!/usr/bin/env python3
"""Replace only cache_storage in the exact19 archive; retain all other members."""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser()
for name in ['archive','commands','output']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();r=Path(__file__).resolve().parents[1];a.output.mkdir(exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(a.archive)=='04aa67bcc77f4a2db549291b17d43d5202337358a877f08d4d04f1188a746265'
rows=json.loads(a.commands.read_text());c=next(x['command'].copy() for x in rows if x['name']=='src__video_core__cache_storage.cpp.o');source=Path(c[c.index('-c')+1]);patched=a.output/'cache_storage.cpp'
subprocess.run([sys.executable,str(r/'scripts/t238_profile_overlay.py'),'--source',str(source),'--output',str(patched)],check=True)
inc=a.output/'include';inc.mkdir();shutil.copyfile(r/'renderer/switch_videocore/include/t235_shader_package.h',inc/'t235_shader_package.h');shutil.copyfile(r/'renderer/switch_videocore/include/t238_profile_capture.h',inc/'t238_profile_capture.h');c[1:1]=['-I'+str(inc)];c[c.index('-c')+1]=str(patched);obj=a.output/'src__video_core__cache_storage.cpp.o';c[c.index('-o')+1]=str(obj)
with (a.output/'compile.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
lib=a.output/'libshadps4_videocore_sw2.a';shutil.copyfile(a.archive,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
subprocess.run([ar,'r',str(lib),str(obj)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
names=subprocess.check_output([ar,'t',str(a.archive)],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()
changed=[n for n in names if subprocess.check_output([ar,'p',str(a.archive),n])!=subprocess.check_output([ar,'p',str(lib),n])];assert changed==[obj.name]
(a.output/'manifest.json').write_text(json.dumps(dict(base_sha256=sha(a.archive),archive_sha256=sha(lib),changed_members=changed,source=str(source),source_sha256=sha(source),patched_sha256=sha(patched),command=c),indent=2));print('PASS',sha(lib))
