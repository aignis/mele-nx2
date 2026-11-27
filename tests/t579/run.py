from pathlib import Path
import subprocess,tempfile
r=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as d:
 exe=str(Path(d)/'arming');subprocess.run(['g++','-std=c++20','-O2','-pthread','-DT577_ENABLE=1','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include','-I'+str(r/'renderer/switch_videocore/include'),str(r/'tests/t579/arming.cpp'),'-o',exe],check=True);subprocess.run([exe],check=True)
s=(r/'runtime/switch/source/lift_overlay.c').read_text();assert 'Capturar progreso GPU [A]' in s and 's->selected==3)s->marker++' in s
s=(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text();assert s.count('T577::Allocate()')==1 and 'compare_exchange_strong(expected,2' in s

with tempfile.TemporaryDirectory() as d:
 exe=str(Path(d)/'overlay');subprocess.run(['gcc','-std=gnu11','-I'+str(r/'runtime/switch/source'),str(r/'tests/t579/overlay.c'),str(r/'runtime/switch/source/lift_overlay.c'),'-o',exe],check=True);subprocess.run([exe],check=True)
print('PASS dedicated overlay action and normal marker preserved')
