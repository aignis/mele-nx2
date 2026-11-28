#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t63';out.mkdir(parents=True,exist_ok=True)
def git(*a):return subprocess.check_output(['git',*a],cwd=r,text=True)
base=git('rev-parse','412c7477').strip();assert git('merge-base','HEAD',base).strip()==base
unchanged=['scripts/t662_eos_overlay.py','renderer/switch_videocore/include/t662_eos.h','renderer/switch_videocore/include/t8_diag_switches.h','runtime/bare/libc_shims.c']
for f in unchanged:assert (r/f).read_text()==git('show',base+':'+f),f
callers=git('grep','-n','-E','t8_diag_(set|reset)\\(','--','renderer/switch_videocore','runtime')
assert 'abi/backend.cpp' in callers and 'runtime/switch/source/lift_overlay.c' in callers
fios=git('grep','-n','-E','t537_bink_handle|fios_hclose|fios_hread|fios_handles.*used.*=','--','runtime/bare/libc_shims.c')
vc=r/'renderer/switch_videocore';s=(vc/'nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text()
# Preserve productive Wait and Finish call inventory across both compile branches.
old=git('show',base+':renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp')
for token in ['master_semaphore.Wait(', 'Wait(presubmit_tick);','T8::Profile::CountFinish();']:
 assert s.count(token)==old.count(token),(token,s.count(token),old.count(token))
assert 'T8::Diag::Get(T8_DIAG_BINK_FINISH) && bink_active' in s
sys.path.insert(0,str(r/'scripts'));from t63_submit_overlay import transform
from t662_eos_overlay import transform as eos
original=Path('/home/icasula/e3-t529-nro49-build/tree/video_core/amdgpu/liverpool.cpp').read_text()
x=transform(eos(original));assert x.count('++T63::dcb_begin')==x.count('++T63::dcb_end')==1
assert x.split('\n#else\n',1)[1]==original.split('\n#else\n',1)[1]
record=dict(base=base,callers=callers.splitlines(),fios=fios.splitlines(),unchanged=unchanged,
 scope='successful SubmitExecution tick; positive FIOS BIK read until FHClose; Terminate unchanged no-op',
 proof='host/QEMU mock Vulkan results; real FIOS dispatcher; no physical validation',
 procedure=str(r/'tests/t63/procedure.py'))
(out/'audit.json').write_text(json.dumps(record,indent=2)+'\n');print('T63 SOURCE AUDIT PASS',base)
