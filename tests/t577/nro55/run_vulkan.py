from pathlib import Path
import subprocess,sys,os,json
r=Path(__file__).resolve().parents[3];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False,parents=True)
prefix=(r/'tests/t537/test_ring.py').read_text().split('prefix=r"""')[1].split('"""')[0]
s=(r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp').read_text();ring=s[s.index('#include <mutex>',s.index('extern "C" void t8_oom_report')):].replace('#include "t32_drain.h"','')
probe=(r/'tests/t577/nro55/vulkan.cpp').read_text().replace('// FATAL_SETUP','assert(lift_session_reserve("runs","0123456789abcdef0123456789abcdef",1,2));char fatal_path[512];assert(lift_session_path(fatal_path,sizeof fatal_path,"t8-fatal.log"));').replace('"FATAL_PATH"','fatal_path')
source='#include "t577_progress.h"\n'+prefix+ring+probe
(out/'probe.cpp').write_text(source)
subprocess.run(['gcc','-std=gnu11','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(out/'session.o')],check=True)
cmd=['g++','-std=c++20','-O2','-pthread','-I'+str(r/'renderer/switch_videocore/include'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(out/'probe.cpp'),str(out/'session.o'),'-lvulkan','-o',str(out/'probe')]
(out/'command.json').write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,check=True)
env=dict(os.environ);env['VK_ICD_FILENAMES']='/usr/share/vulkan/icd.d/lvp_icd.json'
with (out/'run.log').open('w') as f:subprocess.run([str(out/'probe')],cwd=out,env=env,stdout=f,stderr=f,check=True,timeout=30)
print((out/'run.log').read_text());print('capture',out/'capture.log')
