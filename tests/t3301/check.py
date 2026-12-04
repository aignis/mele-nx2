#!/usr/bin/env python3
import pathlib, subprocess, sys, json
root=pathlib.Path(__file__).resolve().parents[2]
out=pathlib.Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
for name in ('terminal','session'):
 cmd=['cc','-std=gnu11','-O1','-ffunction-sections','-fdata-sections','-I'+str(root/'runtime/switch/source'),'-I'+str(root/'runtime/switch/profiler'),str(root/'tests/t3301'/f'{name}.c'),'-pthread','-Wl,--gc-sections','-o',str(out/name)]
 subprocess.run(cmd,check=True)
subprocess.run([str(out/'session')],check=True)
real=pathlib.Path(sys.argv[2]).read_text()
fragments=[line.split(' payload=',1)[1] for line in real.splitlines() if 'event=stderr_critical ' in line]
assert fragments==['T8B_ERROR ', ' io_error='],fragments
# Lost bytes cannot be reconstructed: replay only the surviving real fragments.
fixture=out/'real-fragments.txt';fixture.write_text(''.join(fragments)+'\n')
journal=out/'terminal.log'
assert not journal.exists(), 'Use a fresh output directory (exclusive journal open)'
subprocess.run([str(out/'terminal'),str(journal),str(fixture)],check=True)
lines=[x.split(' payload=',1)[1] for x in journal.read_text().splitlines() if ' event=stderr_' in x]
assert lines[:5]==['T8B_ERROR  io_error=','T8B_ERROR operation=close message=failed errno=5 io_error=18446744073709551615','error missing','io_error=0','io_error=17'],lines[:5]
assert ''.join(lines[5:])=='x'*7000
assert len(lines)==8
print('PASS: real surviving fragments (absent value remains absent), zero/nonzero/full-width numeric, byte splits, multiple lines, bounded overflow; injected open/fsync/write/close and first errno including zero')
