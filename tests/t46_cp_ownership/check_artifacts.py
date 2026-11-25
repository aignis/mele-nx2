#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Compile the actual Switch consumers and replay the original menu DCB.
from pathlib import Path
import json,subprocess,os,hashlib,sys
project=Path(__file__).resolve().parents[2];root=Path(sys.argv[1]).resolve();resume='--resume' in sys.argv;assert root.is_relative_to(Path('/home/icasula')) and (root/'summary.json').is_file()
old=Path('/home/icasula/e3-t37-readback-20261125b');base=Path('/home/icasula/e3-t8-videocore-20261123');commands=[]
def run(cmd,label,cwd=None,extra=None,timeout=600):
 cmd=list(map(str,cmd));env=dict(os.environ);env.update(extra or {});p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
 (root/(label+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(label=label,command=cmd,cwd=str(cwd),environment=extra,exit=p.returncode));(root/'artifact-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 print(label,p.returncode,flush=True);assert p.returncode==0,(label,(p.stdout+p.stderr)[-2000:]);return p.stdout+p.stderr
c=json.loads((base/'toolchain-flags.json').read_text());flags=[('-O2' if x=='-O0' else x).replace(str(base/'include'),str(root/'include')) for x in c['flags']]
flags+=['-mno-outline-atomics','-D__SWITCH2__','-include',str(root/'include/t8_guest_memory.h'),'-I'+str(project/'renderer/switch_videocore/abi')]
sw=root/'switch';sw.mkdir(exist_ok=resume);objects=[]
for name,path in [('liverpool',root/'src/video_core/amdgpu/liverpool.cpp'),('buffer',root/'src/video_core/buffer_cache/buffer_cache.cpp'),('rasterizer',root/'src/video_core/renderer_vulkan/vk_rasterizer.cpp')]:
 obj=sw/(name+'.o');run([c['cc'],*flags,'-c',path,'-o',obj],'switch-'+name);objects.append(obj)
archive=sw/'cp-consumers.a';run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',archive,*objects],'switch-archive')
run(['/usr/bin/python3',project/'scripts/t8b_audit_switch_tls.py',archive,sw/'tls-audit.json','--require-clean'],'switch-tls')
prior=json.loads((old/'commands.json').read_text())
link=next(x for x in prior if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(old/'native/fixed-bank'))
repl={str(old/'native/bank.o'):'/home/icasula/e3-t8b-nodrain-native-20261123/main.o',str(old/'native/memory.o'):str(old/'native/control-memory.o'),str(old/'native/liverpool.o'):str(root/'fixed-liverpool.o'),str(old/'native/buffer.o'):str(root/'fixed-buffer.o')}
cmd=[repl.get(x,x) for x in link['command']];cmd[cmd.index('-o')+1]=str(root/'native-replay');cmd.append(str(root/'hooks.o'));run(cmd,'link-menu-replay',cwd='/home/icasula/e3-t5-f952-20261123/build')
rd=root/'menu-1686';rd.mkdir(exist_ok=resume);(rd/'user-data').mkdir(exist_ok=resume)
log=run(['/usr/bin/xvfb-run','-a','-e',rd/'xvfb.log',root/'native-replay','/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json','0x56420000'],'menu-1686',cwd=rd,extra=dict(SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data')),timeout=180)
assert 'T8B_NATIVE_FAIL' not in log and 'T8B_ERROR' not in log
actual=(rd/'present-0.rgba').read_bytes();reference=Path('/home/icasula/e3-t30-menu-20261125a/1686/present-0.rgba').read_bytes()
changed=sum(actual[i:i+4]!=reference[i:i+4] for i in range(0,len(actual),4));delta=max(abs(a-b) for a,b in zip(actual,reference));assert changed<=40 and delta<=1,(changed,delta)
result=dict(menu=dict(exit=0,changed_pixels=changed,max_channel_delta=delta,first_rgba_sha256=hashlib.sha256(actual).hexdigest(),binary_sha256=hashlib.sha256((root/'native-replay').read_bytes()).hexdigest()),switch=dict(objects={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in objects},tls_audit=str(sw/'tls-audit.json')),scope='Renderer/bank only; no native guest boot, NRO or console FPS claim.')
(root/'artifact-summary.json').write_text(json.dumps(result,indent=2)+'\n');print('T46_ARTIFACTS_COMPLETE',flush=True)
