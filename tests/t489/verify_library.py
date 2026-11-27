from pathlib import Path
import json,subprocess,hashlib,sys
r=Path(__file__).resolve().parents[2];out=Path('/home/icasula/e3-t489-phase2-lib');lib=out/'libshadps4_videocore_sw2.a'
# Refresh the final backend within the same tree and compile environment.
f=out/'tree/backend.cpp';f.write_text((r/'renderer/switch_videocore/abi/backend.cpp').read_text())
c=json.loads((out/'backend.cpp.o.json').read_text());subprocess.run(c,check=True)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
subprocess.run([ar,'rU',str(lib),str(out/'backend.cpp.o')],check=True)
sys.path.insert(0,str(r/'scripts'));import check_nro
findings=check_nro.check_videocore_archive(str(lib),require_mrt_remap=True)
(out/'check_nro.json').write_text(json.dumps([dict(name=x.name,verdict=x.verdict,detail=x.detail) for x in findings],indent=2));print(findings)
assert all(x.ok() for x in findings)
rows=check_nro._parse_ar_members(lib.read_bytes());assert not any(t==0 for n,t,b in rows if n.startswith(('src__shader_recompiler__','src__video_core__renderer_vulkan__')))
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(lib)],text=True);(out/'nm.txt').write_text(nm)
for symbol in ['lift_overlay_diagnostic_count','lift_overlay_diagnostic_line','lift_overlay_diagnostic_action','T487::FrameBoundary','t488_present_requires_finish','lift_vc_present']:
 assert any(' T '+symbol in line for line in nm.splitlines()),symbol
print('STRONG SYMBOLS PASS');print('SHA256',hashlib.sha256(lib.read_bytes()).hexdigest())
