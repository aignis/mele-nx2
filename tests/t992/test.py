from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t992';o.mkdir(parents=True,exist_ok=True)
(o/'t8_dirty_scanner.h').write_bytes((r/'renderer/switch_videocore/include/t8_dirty_scanner.h').read_bytes())
inc=r/'renderer/switch_videocore/include';diag=r/'renderer/switch_videocore/diagnostics'
for enabled in [0,1]:
 cmd=['g++','-std=c++20','-O2','-pthread','-DT8_HASH_DEFAULT=T8_HASH_FULL',f'-DT992_IMPORT_RESCAN={enabled}','-I'+str(o),'-I'+str(r/'tests/t471/stubs'),'-I'+str(inc),'-I'+str(diag),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash',str(r/'tests/t992/rescan.cpp'),'-l:libxxhash.so.0','-o',str(o/f'test-{enabled}')]
 subprocess.run(cmd,check=True)
 with (o/f'test-{enabled}.log').open('w') as log:subprocess.run([str(o/f'test-{enabled}')],stdout=log,stderr=log,check=True)
 if enabled:
  text=(o/'test-1.log').read_text();assert 'scan_initial=3 scan_changed=0 invalidations=3 changed_invalidations=0' in text;assert 'scan_initial=0 scan_changed=3 invalidations=3 changed_invalidations=3' in text
 print('PASS probe',enabled,flush=True)
with (o/'t400.log').open('w') as log:subprocess.run(['python3',str(r/'tests/t400/run.py')],stdout=log,stderr=log,check=True)
print('PASS T400',flush=True)
for mode in ['T8_HASH_TRACKED','T8_HASH_FULL']:
 cmd=['clang++-19','-std=c++23','-O2','-pthread',f'-DT8_HASH_DEFAULT={mode}','-I'+str(o),'-I'+str(r/'tests/t471/stubs'),'-I'+str(inc),'-I'+str(diag),'-I'+str(r/'runtime/switch/source'),str(r/'tests/t992/defaults.cpp'),str(r/'tests/t992/diag_stubs.cpp'),str(diag/'t8_diag_switches.cpp'),'-o',str(o/'defaults')]
 subprocess.run(cmd,check=True);subprocess.run([str(o/'defaults')],check=True);print('PASS default/reset',mode,flush=True)
cmd=['clang++-19','-std=c++23','-O2','-pthread','-I'+str(o),'-I'+str(r/'tests/t471/stubs'),'-I'+str(inc),'-I'+str(diag),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash','-DXXH_INLINE_ALL',str(r/'tests/t471/hash_modes_test.cpp'),str(r/'tests/t992/diag_stubs.cpp'),str(diag/'t8_diag_switches.cpp'),'-o',str(o/'hash-modes')]
subprocess.run(cmd,check=True);subprocess.run([str(o/'hash-modes')],check=True);print('PASS T471 hash modes',flush=True)
