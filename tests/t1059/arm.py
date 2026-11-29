from pathlib import Path
import json,subprocess,time
R=Path(__file__).resolve().parents[2];O=R/'out/t1059';T=O/'tree';S=O/'sysroot/usr/aarch64-linux-gnu/include/c++/13'
if not S.exists():
 subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross'],cwd=O,check=True,stdout=subprocess.DEVNULL)
 packages=list(O.glob('libstdc++-13-dev-arm64-cross*.deb'));assert len(packages)==1
 subprocess.run(['dpkg-deb','-x',str(packages[0]),str(O/'sysroot')],check=True)
b=json.loads(Path('/home/icasula/e2-t73-offline-reader/out/t985/decoder-state/build.json').read_text());incs=[]
for i,x in enumerate(b['compile']):
 if x.startswith('-I'):incs.append(x)
 if x=='-isystem':incs.extend([x,b['compile'][i+1]])
cmd=['clang++-19','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-fuse-ld=/usr/bin/aarch64-linux-gnu-ld','-static','-std=c++23','-O2','-DNDEBUG','-D__SWITCH__','-DT1059_TEST_IO','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-I'+str(O/'fixture-include'),'-I'+str(T),'-I'+str(O),'-include',str(T/'t8_guest_memory.h'),'-isystem',str(S),'-isystem',str(S/'aarch64-linux-gnu'),*incs,str(R/'tests/t1059/fixture.cpp'),str(O/'sysroot/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a'),'-nodefaultlibs','-Wl,--start-group','-lm','-lc','-lgcc','-lgcc_eh','-Wl,--end-group','-o',str(O/'fixture-arm')]
with (O/'arm-build.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
(O/'arm-command.json').write_text(json.dumps(cmd))
run=O/('qemu-fixture-'+str(time.time_ns()))
with (O/'qemu.log').open('w') as f:subprocess.run(['qemu-aarch64-static',str(O/'fixture-arm'),str(run)],stdout=f,stderr=f,check=True)
print('PASS QEMU ARM64 fixture',flush=True)
