#!/usr/bin/env python3
# Reproducible E2 handoff: exact63 base, no NRO/FTP.
from pathlib import Path
import hashlib,json,subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t703';build=out/'switch'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git',*a],cwd=r,text=True).strip()
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
objects=[]
names=['backend.cpp.o','src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__amdgpu__liverpool.cpp.o','t8_diag_switches.cpp.o','src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o']
for name in names:
 obj=build/name;cmd=json.loads((build/(name+'.json')).read_text())
 assert cmd[cmd.index('-o')+1]==str(obj)
 src=Path(cmd[cmd.index('-c')+1]);assert src.is_relative_to(build/'tree')
 deps=(build/(name+'.d')).read_text()
 assert '/home/icasula/e2-integration-me1/out/nro54-library/tree' not in deps
 assert '/home/icasula/e3-t529-nro49-build/tree' not in deps
 assert 't63_submit_gate.h' in deps or name.endswith('vk_rasterizer.cpp.o') or (name=='backend.cpp.o' and 't8_overlay_bridge.inc' in deps)
 symbols=subprocess.check_output([nm,'-C',str(obj)],text=True)
 (build/(name+'.nm')).write_text(symbols)
 if name.endswith('vk_scheduler.cpp.o'):
  assert 't537_bink_active' not in symbols and 'T63::waits' in symbols
 if name=='backend.cpp.o':
  assert ' T lift_overlay_diagnostic_line' in symbols
 if name=='t8_diag_switches.cpp.o':
  assert ' T t63_gate_format' in symbols and ' T t8_diag_reset' in symbols
 if name.endswith('buffer.cpp.o'):
  assert ' T t537_bink_handle' in symbols
 objects.append(dict(member=name,path=str(obj),sha256=sha(obj),source=str(src),source_sha256=sha(src),command_sha256=sha(build/(name+'.json')),depfile_sha256=sha(build/(name+'.d'))))
# Match each changed production source to the compiled tree, not just its object name.
for src,dst in [
 ('renderer/switch_videocore/diagnostics/t8_diag_switches.cpp','t8_diag_switches.cpp'),
 ('renderer/switch_videocore/include/t8_overlay_bridge.inc','t8_overlay_bridge.inc'),
 ('renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_scheduler.cpp')]:
 expected=(r/src).read_text()
 if dst.endswith('.cpp') and '/' not in dst: expected=expected.replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/')
 assert expected==(build/'tree'/dst).read_text(),(src,dst)
head=git('rev-parse','HEAD');remote=git('ls-remote','origin','refs/heads/e1/t703-global-gate').split()[0]
assert head==remote
assert not git('status','--porcelain')
test=(out/'test.log').read_text()
for token in ['aarch64 0','T703 PASS','REAL FIOS PASS','SAMPLER CADENCE PASS','PROFILE_SESSION_PASS']:assert token in test,token
receipt=dict(commit=head,remote=remote,base=git('rev-parse','c88b60cb'),branch='e1/t703-global-gate',
 objects=objects,tests_log=str(out/'test.log'),tests_sha256=sha(out/'test.log'),audit=str(out/'audit.json'),
 scope='Explicit Global submit wait Off/On; Off boot/reset; every successful submitted tick eligible independent of BIK handle',
 abi='Headers and option index unchanged; slot4 legacy internal name T8_DIAG_BINK_FINISH now controls global wait',
 integration='Replace these seven archive members on exact63; runtime objects unchanged; do not merge audio66/resolution65; E2 links candidate67',
 physical='Not tested on Switch; no cause attribution; no NRO or FTP performed')
path=out/'delivery.json';path.write_text(json.dumps(receipt,indent=2)+chr(10))
print('T703 DELIVERY PASS',len(objects),'Switch objects',path,'sha256',sha(path))
