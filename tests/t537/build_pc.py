from pathlib import Path
import json,subprocess,concurrent.futures,runpy
r=Path('/home/icasula/e1-t537-crash-bink-instrument');e=Path('/home/icasula/e1-t537-evidence');out=e/'pc';out.mkdir(exist_ok=True)
base=Path('/home/icasula/e1-t427-pc-bank/t529/after');cs=json.loads((base/'commands.json').read_text());work='/home/icasula/e3-t5-f952-20261123/build'
new=[]; replacements={}
for c0 in cs[:-1]:
 c=c0.copy()
 if not any(x in c[-1] for x in ['vk_rasterizer.cpp','vk_scheduler.cpp','texture_cache.cpp','buffer_cache.cpp']):continue
 src=r/'renderer/switch_videocore/nro32/src/video_core'/('renderer_vulkan' if 'vk_' in Path(c[-1]).name else ('texture_cache' if 'texture_cache.cpp' in c[-1] else 'buffer_cache'))/Path(c[-1]).name
 target=out/(src.name+'.o');replacements[c[c.index('-o')+1]]=str(target);c[-1]=str(src);c[c.index('-o')+1]=str(target)
 c[1:1]=['-I'+str(r/'renderer/switch_videocore/nro32/include'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics')];new.append(c)
# Compile same RAM ring used on Switch; providers are absent in the replay harness.
s=(r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp').read_text();s=s[s.index('#include <mutex>',s.index('extern "C" void t8_oom_report')):].replace('#include "t32_drain.h"','')
ns=runpy.run_path(str(r/'tests/t537/test_ring.py'));prefix=ns['prefix'].replace('extern "C" int lift_session_fatal_write(const char*,unsigned long);','extern "C" int lift_session_fatal_write(const char*,unsigned long){return 0;}')
(out/'ring.cpp').write_text(prefix+s)
c=cs[7].copy();c[-1]=str(out/'ring.cpp');c[c.index('-o')+1]=str(out/'ring.o');new.append(c)
c=cs[7].copy();c[-1]=str(r/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp');c[c.index('-o')+1]=str(out/'diag.o');c[1:1]=['-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source')];new.append(c)
def build(c):
 p=subprocess.run(c,cwd=work,capture_output=True,text=True);(out/(Path(c[-1]).name+'.log')).write_text(p.stdout+p.stderr);return Path(c[-1]).name,p.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for name,rc in pool.map(build,new):
  print(name,rc,flush=True)
  if rc:raise SystemExit(1)
link=[replacements.get(x,x) for x in cs[-1]];link[link.index('-o')+1]=str(out/'replay');link=[str(out/'diag.o') if x=='/home/icasula/e3-t471-pc/diag.o' else x for x in link];link.append(str(out/'ring.o'))
p=subprocess.run(link,cwd=work,capture_output=True,text=True);(out/'link.log').write_text(p.stdout+p.stderr);print('link',p.returncode,flush=True);assert p.returncode==0
