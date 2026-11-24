#!/usr/bin/env python3
import argparse,json,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--instance-overlay',type=Path,required=True);p.add_argument('--commands',type=Path,required=True);a=p.parse_args();r=Path(__file__).resolve().parents[2];d=r/'renderer/switch_videocore/diagnostics'
with tempfile.TemporaryDirectory() as tmp:
 o=Path(tmp);subprocess.run(['python3',str(r/'scripts/t8_oom_overlay.py'),'--upstream',str(a.upstream),'--instance-overlay',str(a.instance_overlay),'--output',str(o)],check=True)
 # Negative gates: both modified source inputs must be rejected before producing output.
 bad=o/'bad-instance.cpp';bad.write_bytes(a.instance_overlay.read_bytes()+b'\n/* changed */\n')
 cmd=['python3',str(r/'scripts/t8_oom_overlay.py'),'--upstream',str(a.upstream),'--instance-overlay',str(bad),'--output',str(o/'bad-output')]
 q=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);assert q.returncode and 'instance overlay differs' in q.stdout and not (o/'bad-output').exists()
 clone=o/'dirty-upstream';subprocess.run(['git','clone','--quiet','--shared','--no-checkout',str(a.upstream),str(clone)],check=True)
 subprocess.run(['git','-C',str(clone),'checkout','f952ac205b8b31f52e47c37a15e0b22b9558f2aa','--','src/video_core/buffer_cache/buffer.cpp','src/video_core/renderer_vulkan/vk_instance.cpp'],check=True)
 with (clone/'src/video_core/buffer_cache/buffer.cpp').open('ab') as f:f.write(b'\n/* changed */\n')
 cmd=['python3',str(r/'scripts/t8_oom_overlay.py'),'--upstream',str(clone),'--instance-overlay',str(a.instance_overlay),'--output',str(o/'bad-upstream-output')]
 q=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);assert q.returncode and 'untrusted upstream source' in q.stdout and not (o/'bad-upstream-output').exists()
 print('SOURCE_PROVENANCE_TAMPER_REJECTION_PASS',flush=True)
 subprocess.run(['cc','-std=c11','-O2','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(o/'session.o')],check=True)
 subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-I'+str(d),'-I'+str(a.upstream/'externals/vma/include'),'-I'+str(a.upstream/'externals/vulkan-headers/include'),str(r/'tests/e2_oom/test.cpp'),str(d/'t8_oom_diag.cpp'),str(o/'session.o'),'-Wl,--wrap=malloc','-Wl,--wrap=open','-Wl,--wrap=write','-Wl,--wrap=fsync','-Wl,--wrap=close','-o',str(o/'test')],check=True);subprocess.run([str(o/'test')],check=True)
 subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-I'+str(d),'-I'+str(a.upstream/'externals/vma/include'),'-I'+str(a.upstream/'externals/vulkan-headers/include'),str(r/'tests/e2_oom/real_sink.cpp'),str(d/'t8_oom_diag.cpp'),str(o/'session.o'),'-Wl,--wrap=fsync','-o',str(o/'real-sink')],check=True)
 (o/'sdmc:/me1').mkdir(parents=True);subprocess.run([str(o/'real-sink')],cwd=o,check=True)
 marker=(o/'session.partial').read_text();dump=(o/'sdmc:/me1/t8-oom.log').read_text();identity='build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002'
 assert 'RUN_BEGIN '+identity in marker and 'RUN_END '+identity in marker and identity+' tick=987654321 tick_freq=19200000' in dump
 print('REAL_FILE_SESSION_ID_FSYNC_BEFORE_RETURN_PASS',flush=True)
 commands=json.loads(a.commands.read_text());c=next(x['command'] for x in commands if x['command'] and x['command'][0].endswith('aarch64-none-elf-g++') and '-c' in x['command']); flags=c[1:c.index('-c')]; flags.insert(0,'-I'+str(d));assert '-O2' in flags and '-mno-outline-atomics' in flags
 for name in ['buffer_cache/buffer.cpp','renderer_vulkan/vk_instance.cpp']:
  obj=o/(name.replace('/','_')+'.o');subprocess.run([c[0],*flags,'-c',str(o/'src/video_core'/name),'-o',str(obj)],check=True)
  asm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(obj)],text=True)
  for bad in ('tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag'):
   if bad in asm.lower():raise RuntimeError(f'{name}: forbidden {bad}')
  symbols=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(obj)],text=True)
  if name.startswith('buffer_cache/'):
   assert ' U lift_session_build' in symbols and ' U lift_session_run' in symbols and ' T t8_oom_report' in symbols
  else: assert ' U t8_oom_init' in symbols
  print('DEVKITA64_OBJECT_ISA_SESSION_SYMBOLS_PASS',name,flush=True)
