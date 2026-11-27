from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2];out=Path('/home/icasula/e3-t499-host');out.mkdir(exist_ok=True)
cmd=['clang++-19','-std=c++23','-O2','-pthread','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),'-DT8_DIAG_TEST_ROOT="/tmp/t471-diag-unit/"',str(r/'tests/t471/switches_test.cpp'),str(r/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp'),'-o',str(out/'test')]
subprocess.run(cmd,check=True);subprocess.run([str(out/'test')],check=True)
# The public overlay interface must compile as C, independently of C++ implementation.
subprocess.run(['clang-19','-x','c','-fsyntax-only','-I'+str(r/'renderer/switch_videocore/include'),'-include','t8_diag_switches.h','/dev/null'],check=True)

(out/'t8_dirty_scanner.h').write_bytes((r/'renderer/switch_videocore/include/t8_dirty_scanner.h').read_bytes())
cmd=['clang++-19','-std=c++23','-O2','-pthread','-I'+str(out),'-I'+str(r/'tests/t471/stubs'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics'),'-I'+str(r/'runtime/switch/source'),str(r/'tests/t471/hash_modes_test.cpp'),str(r/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp'),'-DXXH_INLINE_ALL','-I'+str(next(Path('/home/icasula/e3-t5-f952-20261123/upstream/externals').rglob('xxhash.h')).parent),'-o',str(out/'hash-test')]
subprocess.run(cmd,check=True);subprocess.run([str(out/'hash-test')],check=True)

for name in ['cp_scope','overlay_modes']:
 subprocess.run(['clang++-19','-std=c++23','-O2','-pthread','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),str(r/'tests/t499'/ (name+'.cpp')),'-o',str(out/name)],check=True)
 subprocess.run([str(out/name)],check=True)
subprocess.run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-I'+str(r/'runtime/switch/source'),str(r/'runtime/switch/test/test_profile_integration.c'),str(r/'runtime/switch/source/lift_profile_integration.c'),str(r/'runtime/switch/source/lift_session.c'),'-o',str(out/'profile')],check=True)
subprocess.run([str(out/'profile')],check=True)
