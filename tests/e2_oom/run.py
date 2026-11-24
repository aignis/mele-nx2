#!/usr/bin/env python3
import argparse,json,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,default=Path.home()/'e3-t5-f952-20261123/upstream');p.add_argument('--instance-overlay',type=Path,default=Path.home()/'e4-vc-5047-build/build-5047g/src/video_core/renderer_vulkan/vk_instance.cpp');p.add_argument('--toolchain',type=Path,default=Path.home()/'e3-t8-videocore-20261123/toolchain-flags.json');a=p.parse_args();r=Path(__file__).resolve().parents[2];d=r/'renderer/switch_videocore/diagnostics'
with tempfile.TemporaryDirectory() as tmp:
 o=Path(tmp);subprocess.run(['python3',str(r/'scripts/t8_oom_overlay.py'),'--upstream',str(a.upstream),'--instance-overlay',str(a.instance_overlay),'--output',str(o)],check=True)
 subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-I'+str(d),'-I'+str(a.upstream/'externals/vma/include'),'-I'+str(a.upstream/'externals/vulkan-headers/include'),str(r/'tests/e2_oom/test.cpp'),str(d/'t8_oom_diag.cpp'),'-Wl,--wrap=malloc','-Wl,--wrap=open','-Wl,--wrap=write','-o',str(o/'test')],check=True);subprocess.run([str(o/'test')],check=True)
 c=json.loads(a.toolchain.read_text());flags=c['flags'];flags[flags.index('-O0')]='-O2';flags.insert(0,'-I'+str(d))
 for name in ['buffer_cache/buffer.cpp','renderer_vulkan/vk_instance.cpp']:
  obj=o/(name.replace('/','_')+'.o');subprocess.run([c['cc'],*flags,'-c',str(o/'src/video_core'/name),'-o',str(obj)],check=True)
  asm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(obj)],text=True)
  for bad in ('tpidr_el0','tpidr2_el0','gcspr_el0','axflag','xaflag'):
   if bad in asm.lower():raise RuntimeError(f'{name}: forbidden {bad}')
  print('DEVKITA64_OBJECT_ISA_PASS',name,flush=True)
