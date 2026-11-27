from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2];out=Path('/home/icasula/e3-t489-host');out.mkdir(exist_ok=True)
assert 'SHADERS: M%u L%u (REINICIO)' in (r/'renderer/switch_videocore/include/t8_overlay_bridge.inc').read_text()
inc=r/'renderer/switch_videocore/include'
for name,src in [('passes',r/'tests/t487_gpu_passes_test.cpp'),('slots',r/'tests/t488_present_slots.cpp'),('hud',r/'renderer/switch_videocore/tests/t377_hud_test.cpp'),('panel',r/'tests/t481/panel.cpp'),('visual',r/'tests/t489/visual.cpp')]:
 c=['clang++-19','-std=c++23','-O2','-I'+str(inc),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(src),'-o',str(out/name)]
 if name=="hud": c.append(str(r/"tests/t489/hud_stub.cpp"))
 subprocess.run(c,check=True);subprocess.run([str(out/name)],check=True);print(name,'PASS',flush=True)
