#!/usr/bin/env python3
from pathlib import Path
import json,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t721';base=Path('/home/icasula/e1-t590-native-inputs/out/t285');sysroot=base/'sysroot'
flags=[x.replace(str(base/'overlay'),str(o/'overlay')) for x in json.loads((base/'flags.json').read_text()) if x!='-DNDEBUG']
obj=o/'srt-arena-test.o';binary=o/'srt-arena-test';commands=[]
commands.append(['/usr/bin/clang++-19',*flags,'-c',str(r/'tests/t721/srt_arena.cpp'),'-o',str(obj)])
lib=sysroot/'usr/lib/aarch64-linux-gnu';llvm=sysroot/'usr/lib/llvm-19/lib'
commands.append(['aarch64-linux-gnu-gcc','--sysroot='+str(sysroot),str(obj),'-L'+str(lib),'-L'+str(llvm),'-Wl,-rpath-link,'+str(lib),'-Wl,-rpath-link,'+str(llvm),'-lc++','-lc++abi','-lm','-o',str(binary)])
commands.append(['qemu-aarch64-static','-L',str(sysroot),'-E','LD_LIBRARY_PATH='+str(lib)+':'+str(llvm),str(binary)])
(o/'srt-test-commands.json').write_text(json.dumps(commands,indent=2))
with (o/'srt-test.log').open('w') as log:
 for cmd in commands:subprocess.run(cmd,stdout=log,stderr=log,check=True)
print((o/'srt-test.log').read_text()[-800:])
