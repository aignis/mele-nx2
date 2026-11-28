#!/usr/bin/env python3
from pathlib import Path
import json,subprocess
r=Path(__file__).resolve().parents[2]
def git(*args):return subprocess.check_output(['git',*args],cwd=r,text=True)
base=git('rev-parse','c88b60cb').strip()
assert git('merge-base','HEAD',base).strip()==base
changed=git('diff',base,'--name-only','--','runtime','renderer').splitlines()
expected=['renderer/switch_videocore/diagnostics/t8_diag_switches.cpp','renderer/switch_videocore/include/t8_overlay_bridge.inc','renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp']
assert sorted(changed)==sorted(expected),changed
for name in expected[:2]:
 assert (r/name).is_file()
name=expected[-1];now=(r/name).read_text();old=git('show',base+':'+name)
start=old.index('    const bool bink_active =')
end=old.index('    { T272::Caller refresh_caller',start)
ns=now.index('    // Candidate67:')
ne=now.index('    { T272::Caller refresh_caller',ns)
# Everything outside the gate is byte-identical except the removed unused declaration.
assert now[:ns]==old[:start].replace('extern "C" int t537_bink_active();'+chr(10),'')
assert now[ne:]==old[end:]
assert now[ns:ne].count('master_semaphore.Wait(signal_value);')==1
assert 't537_bink_active' not in now[ns:ne] and '    Finish(' not in now[ns:ne]
assert now.index('ASSERT_MSG(submit_result == vk::Result::eSuccess')<ns
assert 'T63::Submitted(signal_value,true);' in now[ns:ne]
assert 'Global submit wait must boot Off' in now[ns:ne]
# EOS, all shared ABI headers, FIOS, audio, resolution and runtime are exact63.
for name in ['renderer/switch_videocore/include/t8_diag_switches.h','renderer/switch_videocore/include/t63_submit_gate.h','renderer/switch_videocore/include/t662_eos.h','scripts/t662_eos_overlay.py','runtime/bare/libc_shims.c']:
 assert (r/name).read_text()==git('show',base+':'+name),name
out=r/'out/t703';out.mkdir(parents=True,exist_ok=True)
(out/'audit.json').write_text(json.dumps(dict(base=base,changed=changed,proof='Global waits only on successful submitted tick; all other scheduler paths and runtime exact63'),indent=2)+chr(10))
print('T703 SOURCE AUDIT PASS exact63; productive waits, EOS, ABI, audio and resolution preserved')
