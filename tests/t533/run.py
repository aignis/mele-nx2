from pathlib import Path
import json, subprocess, os
os.environ["CC"]="gcc"
r=Path(__file__).resolve().parents[2]; out=r/'out/t533';out.mkdir(parents=True,exist_ok=True)
def run(c): subprocess.run(c,cwd=r,check=True)
inc=['-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source')]
run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','tests/t470_overlay_core_test.c','runtime/switch/source/lift_overlay.c','-o',str(out/'core')]);run([str(out/'core')])
run(['clang++-19','-std=c++23','-O2','-pthread',*inc,'tests/t533/interval.cpp','renderer/switch_videocore/diagnostics/t8_diag_switches.cpp','-o',str(out/'interval')]);run([str(out/'interval')])
run(['g++','-std=c++20','-O2','-DVK_NO_PROTOTYPES',*inc,'tests/t533/cadence.cpp','-o',str(out/'cadence')]);run([str(out/'cadence')])
run(['python3','tests/t472/run.py']);run(['python3','tests/overlay/test_overlay.py']);run(['bash','scripts/test_profile_session.sh'])
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-O2','-Wall','-Wextra','-Werror','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-I/opt/devkitpro/libnx/include',*inc,'-c','runtime/switch/source/lift_overlay.c','-o',str(out/'lift_overlay.o')])
base=Path('/home/icasula/e3-t529-nro49-build')
cmd=json.loads((base/'t8_diag_switches.cpp.o.json').read_text());cmd[1:1]=inc
probe=out/'hud.cpp';probe.write_text('#include <switch.h>\n#include "t8_fps_hud.h"\nvoid test(T8::FpsHud::State&s,uint8_t*p){s.UpdateAndRasterize(1,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,p);}\n')
for name,src in [('diag',r/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp'),('hud',probe)]:
 cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(out/(name+'.o'));cmd[cmd.index('-MF')+1]=str(out/(name+'.d'));run(cmd)
# No new linked artifact is authorized; validate the unchanged input archive.
run(['python3','scripts/check_nro.py',str(base/'libshadps4_videocore_sw2.a')])
print('T533 PASS (no NRO linked)')
