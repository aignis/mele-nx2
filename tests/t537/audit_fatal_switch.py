from pathlib import Path
import sys, json, shutil, subprocess
r=Path(__file__).resolve().parents[2]
base=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
tree=out/'tree'
shutil.copytree(base/'tree',tree,dirs_exist_ok=True,symlinks=True,ignore=shutil.ignore_patterns('src'))
if not (tree/'src').exists():(tree/'src').symlink_to('.')
for d in ['nro32/src','nro32/include','include','diagnostics']:
 shutil.copytree(r/'renderer/switch_videocore'/d,tree,dirs_exist_ok=True)
for f in tree.glob('*.cpp'):
 s=f.read_text();f.write_text(s.replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/'))
f=base/'src__video_core__buffer_cache__buffer.cpp.o.json'
c=[x.replace(str(base/'tree'),str(tree)) for x in json.loads(f.read_text())]
c[c.index('-o')+1]=str(out/'buffer.o');c[c.index('-MF')+1]=str(out/'buffer.d')
(out/'buffer.command.json').write_text(json.dumps(c))
with (out/'buffer.log').open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
assert str(tree/'t8_oom_diag.cpp') in (out/'buffer.d').read_text()
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
c=[cc,'-O2','-Wall','-Wextra','-Werror','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-I/opt/devkitpro/libnx/include','-MD','-MF',str(out/'lift_session.d'),'-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(out/'lift_session.o')]
(out/'session.command.json').write_text(json.dumps(c))
with (out/'session.log').open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
syms=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(out/'buffer.o')],text=True)
assert ' T t33_fatal' in syms
print('T537_SWITCH_PASS buffer.o includes fatal ring; lift_session.o compiled with libnx; depfiles verified')
