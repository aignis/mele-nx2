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
 s=f.read_text().replace('#include "../../../runtime/switch/source/ouncevk_channel_tap.h"','#include "ouncevk_channel_tap.h"');f.write_text(s.replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/'))
shutil.copy2(r/'runtime/switch/source/ouncevk_channel_tap.h',tree/'ouncevk_channel_tap.h')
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
c=[cc,'-O2','-Wall','-Wextra','-Werror','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-mno-outline-atomics','-D__SWITCH__','-MD','-MF',str(out/'tap.d'),'-c',str(r/'runtime/switch/source/ouncevk_channel_tap.c'),'-o',str(out/'tap.o')]
subprocess.run(c,check=True)
# Recompile all baseline depfile consumers of changed inline header in this one tree.
for f in base.glob('*.o.json'):
 dep=base/(f.name[:-7]+'.d')
 if not dep.exists() or 't351_host_import.h' not in dep.read_text():continue
 c=[x.replace(str(base/'tree'),str(tree)) for x in json.loads(f.read_text())]
 c[c.index('-o')+1]=str(out/f.name[:-5]);c[c.index('-MF')+1]=str(out/(f.name[:-7]+'.d'))
 (out/f.name).write_text(json.dumps(c))
 with (out/(f.name+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
 print('consumer',f.name)
print('T663_SWITCH_PASS tap/session/buffer and all t351 depfile consumers; uniform header')

pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
subprocess.run([pre+'gcc','-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-mno-outline-atomics','-I'+str(r/'runtime/switch/source'),'-c',str(r/'tests/t663/channel.c'),'-o',str(out/'link-mock.o')],check=True)
subprocess.run([pre+'gcc','-nostdlib','-r',str(out/'tap.o'),str(out/'link-mock.o'),'-Wl,--wrap=nvIoctl,--wrap=nvIoctl2','-o',str(out/'link-proof.o')],check=True)
s=subprocess.check_output([pre+'nm',str(out/'link-proof.o')],text=True)
assert ' U __real_nvIoctl' not in s and ' T __wrap_nvIoctl' in s and ' T nvIoctl' in s
(out/'link-proof.nm').write_text(s)
print('T663_SWITCH_RELOCATABLE_LINK_PASS')

subprocess.run([pre+'gcc','-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-I/opt/devkitpro/libnx/include','-I'+str(r/'runtime/switch/source'),'-c',str(r/'tests/t663/abi.c'),'-o',str(out/'abi.o')],check=True)
print('T663_LIBNX_NOTIFICATION_ABI_PASS')
