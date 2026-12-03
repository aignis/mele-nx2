"""Read-only first infrastructure gate for real v2 CE/Liverpool/Vulkan replay."""
from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2556');O.mkdir(exist_ok=True)
exe=Path('/mnt/v/masseffect/me1-sw2/out/t2546/me1_replay-linux')
cmd=['nm','-C',str(exe)];p=subprocess.run(cmd,capture_output=True,text=True,check=True)
terms=['AmdGpu::Liverpool','ProcessCeUpdate','lift_vc_init','lift_vc_submit_gfx','Vulkan::Rasterizer'];counts={t:sum(t in line for line in p.stdout.splitlines()) for t in terms}
assert all(n==0 for n in counts.values()),'Backend symbols now present: re-evaluate gate'
build=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2546/full-build.json').read_text())
link=next(x['command'] for x in build if x['name']=='full-link')
units=[x['command'][-3] for x in build if x['name'].startswith('full-unit-')]
# These are missing entry points, not failures to decode a particular capture.
s=(R/'renderer/replay/me1_replay.cpp').read_text()
a=s.index('std::string replay_capture(');b=s.index('    opt.phase("replay.summary")',a);loop=s[a:b]
assert 'cap.dwords(sub.dcb' in loop and 'sub.ccb' not in loop and 'process_dcb(' in loop
up=Path('/home/icasula/e3-t5-f952-20261123/upstream')
r=dict(task='T2556',status='BLOCKED_EXISTING_LINUX_TARGET_HAS_NO_REAL_BACKEND',binary=str(exe),binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),command=cmd,symbol_counts=counts,full_link=link,compiled_replay_units=units,first_blocker='Existing complete replay target does not link backend/Liverpool/CE/rasterizer. Wiring v2 to its process_dcb or JobRenderer would not execute the required real path.',required_existing_backend_entry=dict(site='renderer/base133/layers/01/backend.cpp:538',symbol='lift_vc_submit_gfx_capture',initialization='Non-Switch lift_vc_init requires real Frontend::WindowSDL and identity-mapped MemoryManager; guest_base must be null'),legacy_loop=dict(site='renderer/replay/me1_replay.cpp:4954',ccb_consumed=False),historical_build_script=dict(path='scripts/t8b_build_library.py',target='Switch archive; references retired /home/icasula/e3-t8-videocore-20261123',root_present=Path('/home/icasula/e3-t8-videocore-20261123').exists()),upstream_snapshot=dict(path=str(up),exists=up.exists(),qualified_as_coherent_f4_host_target=False),next_requirement='A coherent F4 native host target linking real backend/CE/Liverpool/Vulkan plus SDL/identity memory initialization and readback. Reuse an existing target if supplied; backend/CP integration belongs to E1.',limits=['No new renderer or backend edits','No real CE/Liverpool/Vulkan A/B result','T2546 format/direct walker PASS and T2554 sink PASS remain limited evidence','No full rebuild, NRO, FTP or physical capture'])
(O/'infrastructure.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status']);print(counts)
