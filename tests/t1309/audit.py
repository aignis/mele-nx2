#!/usr/bin/env python3
"""Describe the recovered native route and the actual bank run without inferring video completion."""
import hashlib,json,re,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t1309'
WIN=Path('/mnt/v/masseffect/me1-sw2')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(p):return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
exe=WIN/'out/me1-replay/me1_replay.exe'
with exe.open('rb') as f:
 assert f.read(2)==b'MZ';f.seek(0x3c);offset=struct.unpack('<I',f.read(4))[0];f.seek(offset);assert f.read(4)==b'PE\0\0';machine=struct.unpack('<H',f.read(2))[0]
assert machine==0x8664
imports=subprocess.check_output(['objdump','-p',str(exe)],text=True)
(OUT/'windows-replay-imports.txt').write_text(imports)
assert 'vulkan-1.dll' in imports
paths=['renderer/replay/me1_replay.cpp','scripts/build-me1-replay.ps1','scripts/test-end-to-end.ps1','renderer/switch_videocore/abi/lift_videocore_abi.h','runtime/switch/source/lift_videocore_bridge.c']
sources=[record(ROOT/p) for p in paths if (ROOT/p).exists()]
report={'task':'T1309 (banco Vulkan real)','native_executable':record(exe),'native_architecture':'Windows PE x86-64','native_vulkan_import':True,'recovered_native_contract':'Existing me1_replay reads ME1FRAME snapshots; --live invokes a Win32 window. Not launched with --live because GUI is out of scope.','native_scope':'Standalone replay renderer with shader recompiler, not full video_core bank; source/build candidates hashed, exact executable-to-source provenance not asserted','sources':sources,'arm64_contract':'lift_vc_bridge_start calls lift_vc_init in process with guest_base pointer, and LiftVcSpan carries host words pointers; no IPC marshaling in recovered ABI','hardware_incompatibility':'ARM64 Linux in-process video_core cannot load Windows x86-64 vulkan-1.dll or call the PE snapshot executable as its library. Recovered bank selects ARM64 lavapipe. No compatible live NVIDIA route recovered in T590/T721 or native replay recipes.','after_reproduction_only':{'aftermath_enabled':False,'reason':'No target end-of-video DeviceLost reproduced; NVIDIA execution route not available in this bank','existing_sdk_inventory':'/mnt/v/masseffect/me1-sw2/out/t590-resume-20261130/windows-final/windows-gate.json'},'runs':{}}
for name in ['runtime-01','runtime-02']:
 p=OUT/name
 if not (p/'result.json').exists():continue
 log=(p/'qemu.log').read_text(errors='replace')
 flips=[int(x) for x in re.findall(r'RENDER_FLIP id=(\d+)',log)]
 r={'command':record(p/'command.json'),'log':record(p/'qemu.log'),'result':json.loads((p/'result.json').read_text()),'observed_device':re.findall(r'T285_DEVICE name=(.*)',log),'bridge_started':'T590_RENDERER_START rc=0 VC_MOCK=0' in log,'target_movie_path_mentions':log.count('GLO_Relay_LOAD.bik'),'first_flip':flips[0] if flips else None,'last_flip':flips[-1] if flips else None,'readback_files':len(list(p.glob('present-*.json'))),'target_movie_frame_advance_confirmed':False,'target_movie_end_confirmed':False,'target_device_lost_reproduced':False,'gpu_completion_at_target_movie_end':False}
 report['runs'][name]=r
fixture=OUT/'wrapper-fixture/fixture.json'
if fixture.exists():
 f=json.loads(fixture.read_text());assert f['pass_'];report['original_wrapper_fixture']={'receipt':record(fixture),'pass':True,'cases':len(f['cases'])}
(OUT/'route-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'route_receipt':str(OUT/'route-receipt.json'),'runs':report['runs'],'hardware_incompatibility':report['hardware_incompatibility']},indent=2))
