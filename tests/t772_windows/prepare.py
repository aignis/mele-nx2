#!/usr/bin/env python3
"""Materialize the preserved T420 video_core native replay for Windows. Run in WSL."""
from pathlib import Path
import hashlib,json,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'out/t772'
UP=OUT/'upstream'
ORIGINAL=Path('/home/icasula/e3-t5-f952-20261123/upstream')
BANK=Path('/home/icasula/e3-t409-shepard-pc/bank/t420')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if not UP.exists():
 OUT.mkdir(parents=True,exist_ok=True)
 shutil.copytree(ORIGINAL,UP,symlinks=False,ignore=shutil.ignore_patterns('.git'))
receipt={'upstream_commit':subprocess.check_output(['git','-C',str(ORIGINAL),'rev-parse','HEAD'],text=True).strip(),'sources':[]}
# Validate the frozen T420 compiler inventory, rather than substituting the old custom replay.
for row in json.loads((BANK/'provenance.json').read_text()):
 p=Path(row['source']); assert sha(p)==row['source_sha256'],p
receipt['submodules']=subprocess.check_output(['git','-C',str(ORIGINAL),'submodule','status'],text=True).splitlines()
for row in json.loads((BANK.parent/'stubs/provenance.json').read_text()):
 source=Path(next(a for a in row['command'] if a.endswith('.cpp')))
 if not source.exists() and source.name=='readback.cpp':source=ROOT/'tests/t8b_native/readback.cpp'
 assert sha(source)==row['source_sha256'],source
receipt['verified_T420_inventory']=len(json.loads((BANK/'provenance.json').read_text()))
# Windows tar cannot materialize Unix symlinks: copy their actual preserved content.
for p in ORIGINAL.rglob('*'):
 if not p.is_symlink() or '.git' in p.parts:continue
 target=UP/p.relative_to(ORIGINAL)
 if p.is_file() and not target.exists():target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
# Preserve exact harness inputs before platform-only adjustments.
harness=OUT/'harness';harness.mkdir(exist_ok=True)
inputs={'main.cpp':Path('/home/icasula/e3-t588-pc/main.cpp'), 'backend.cpp':BANK/'backend.cpp', 'readback.cpp':ROOT/'tests/t8b_native/readback.cpp'}
expected={'main.cpp':'472ab68d4fd5bae8c95ba07a5f81586c754fd87533eed63e76a2754b61ba18d0','backend.cpp':'e40b1989e87442c02df1385225494114990228e6516a93af19adf6145cd8cfc9','readback.cpp':'a0b8bbb6366c0b3cbab7f2af91cab3656eba3c56514aa2a11a11350199ad3aae'}
for name,p in inputs.items():
 assert sha(p)==expected[name],p
 receipt['sources'].append({'source':str(p),'sha256':sha(p),'output':name})
 s=p.read_text();s=s.replace('#include <unistd.h>','#include "unistd.h"')
 (harness/name).write_text(s)
# T800 observes ownership before/after the existing early reservation; no address relocation.
shutil.copy2(ROOT/'tests/t772_windows/t800_va.h',harness/'t800_va.h')
p=harness/'main.cpp';s=p.read_text()
s='#include "t800_va.h"\n'+s
s=s.replace(' try{',' t800_va("main_entry_before_reservation"); t800_heap_owner(); if(GetEnvironmentVariableA("T800_VA_ONLY",nullptr,0)) ::_exit(0);\n try{')
s=s.replace('auto* memory=Core::Memory::Instance();','t800_va("before_Memory_Instance"); auto* memory=Core::Memory::Instance(); t800_va("after_Memory_Instance");')
s=s.replace('trace("init",lift_vc_init','t800_va("before_vulkan"); trace("init",lift_vc_init')
s=s.replace('  struct Region','  t800_va("after_vulkan_before_mapping");\n  struct Region')
p.write_text(s)
from t850_generate import apply as apply_t850
apply_t850(harness,ROOT)
from t852_generate import apply as apply_t852
apply_t852(harness)
from t853_generate import apply as apply_t853
apply_t853(harness)
# Restore exactly the cache/HUD boundary used with the T420 harness commit, avoiding current session dependencies.
for name in ['t8_guest_memory.h','t8_cache_io.h','t8_fps_hud.h','t8_frame_profile.h','t8_invalidation_queue.h','t8_shutdown_guard.h']:
 rel='renderer/switch_videocore/include/'+name
 data=subprocess.check_output(['git','-C','/home/icasula/e3-t409-shepard-pc','show','HEAD:'+rel])
 (harness/name).write_bytes(data)
(harness/'t8_cache_identity.h').write_text('#pragma once\n#define T8_CACHE_ID "'+hashlib.sha256(b'T772-Windows-cold-validation-only').hexdigest()+'"\n')
shutil.copy2(ROOT/'renderer/switch_videocore/abi/lift_videocore_abi.h',harness)
dest=harness/'renderer/replay';dest.mkdir(parents=True,exist_ok=True)
assert sha(ORIGINAL.parent/'adapter/renderer/replay/capture.h')=='d532274903ee4875a17cd9e7603c9474dc6cd7426112d7b4330fd632bd46f945'
shutil.copy2(ORIGINAL.parent/'adapter/renderer/replay/capture.h',dest/'capture.h')
(harness/'lift_vc_profile.h').write_bytes(subprocess.check_output(['git','-C','/home/icasula/e3-t409-shepard-pc','show','HEAD:runtime/switch/source/lift_vc_profile.h']))
# MSVC CRT equivalents affect host persistence only.
(harness/'unistd.h').write_text('#pragma once\n#include <io.h>\n#include <process.h>\n#define fsync _commit\n#define fileno _fileno\n')
# Full upstream dependency graph, with only the executable entrypoint replaced by frozen replay.
# No guest CPU is executed; the only main is the capture/ABI test.
p=UP/'CMakeLists.txt';s=(ORIGINAL/'CMakeLists.txt').read_text();s=s.replace('    src/main.cpp\n','    "${ME1_T772_HARNESS}/main.cpp"\n    "${ME1_T772_HARNESS}/backend.cpp"\n    "${ME1_T772_HARNESS}/readback.cpp"\n')
s+='\ntarget_include_directories(shadps4 BEFORE PRIVATE "${ME1_T772_HARNESS}" "${ME1_T772_ROOT}" "${ME1_T772_ROOT}/renderer/switch_videocore/abi")\ntarget_compile_definitions(shadps4 PRIVATE T8B_NATIVE_DIAGNOSTICS)\n'
s+='\ntarget_link_options(shadps4 PRIVATE "/MAP")\n'
p.write_text(s)
# Submodule .git points into Linux; pin the prebuilt dependency to its preserved revision.
p=UP/'externals/ffmpeg-core/CMakeLists.txt';s=(ORIGINAL/'externals/ffmpeg-core/CMakeLists.txt').read_text();needle='# Download prebuilt ffmpeg';s=s.replace(needle,'set(FFMPEG_GIT_SHA "94dde08")\n'+needle);p.write_text(s)
# Files referenced by resource packaging but outside copied source roots.
for name in ['LICENSE','README.md']:
 if (ORIGINAL/name).exists():shutil.copy2(ORIGINAL/name,UP/name)
capture_out=OUT/'capture';capture_out.mkdir(exist_ok=True)
manifest=ORIGINAL.parent/'generic-1686-v1/manifest.json'
assert sha(manifest)=='e6cc4e572c09a19aa0ac7ca4b28a817fbc58fb66e022666e18f37302beda37b2'
m=json.loads(manifest.read_text());original_cap=Path(m['capture']);copied_cap=capture_out/original_cap.name
expected_capture='6062401fa89d769a09d56f332316de177ad32f2fe70891d933de286bc6636809'
if not copied_cap.exists():shutil.copyfile(original_cap,copied_cap)
with copied_cap.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected_capture
m['capture']=subprocess.check_output(['wslpath','-w',str(copied_cap)],text=True).strip().replace('\\','/')
(capture_out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
receipt['platform_changes']=['Windows CRT persistence names','Core and sync validation enabled; GPUAV off','Initialize MemoryManager before capture and SDL to reserve low VA; two physical Windows runs still reject captured0x400000 mapping','Process-only implicit-layer disable; no global driver or SDK setting changed']
receipt['capture']={'original_manifest':str(manifest),'sha256':expected_capture,'host_path':m['capture'],'only_manifest_change':'capture host path'}
(OUT/'recovery.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('RECOVERED',receipt['verified_T420_inventory'],'frozen video_core/shader inputs; entrypoint is native capture replay')
