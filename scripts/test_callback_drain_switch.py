import json,hashlib,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]).resolve();cmds=[]
old=Path('/home/icasula/e1-b5-finalclose-build-20261124');commands=json.loads((old/'commands.json').read_text());c=next(x['command'] for x in commands if x['command'][0].endswith('aarch64-none-elf-g++') and '-c' in x['command']);flags=[x.replace(str(old),str(root)) for x in c[1:c.index('-c')]];assert '-O2' in flags
for src in [root/'src/video_core/renderer_vulkan/vk_scheduler.cpp',r/'renderer/switch_videocore/abi/backend.cpp']:
 out=root/(src.name+'.o');command=[c[0],*flags,'-c',str(src),'-o',str(out)];p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(root/(src.name+'.compile.log')).write_text(p.stdout);cmds.append({'command':command,'rc':p.returncode});(root/'callback-commands.json').write_text(json.dumps(cmds,indent=2)+'\n');assert p.returncode==0,p.stdout[-3000:]
 asm=subprocess.check_output(['/usr/bin/llvm-objdump-19','-d',str(out)],text=True).lower();assert not any(x in asm for x in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']),src
(root/'callback-hashes.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'backend.cpp.o',root/'vk_scheduler.cpp.o',root/'include/video_core/renderer_vulkan/vk_scheduler.h',root/'src/video_core/renderer_vulkan/vk_scheduler.cpp']},indent=2)+'\n');print('CALLBACK_DRAIN_DEVKITA64_O2_ISA_PASS MRS_TPIDR_EL0=0')
