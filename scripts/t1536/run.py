from pathlib import Path
import subprocess,json,hashlib,os
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';O=Path('/mnt/v/masseffect/me1-sw2/out/130-producer-integration');B=Path('/home/icasula/e2-t1536-test');B.mkdir(exist_ok=True)
def run(cmd,name):
 p=subprocess.run([str(x) for x in cmd],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=90);(O/(name+'.log')).write_text(p.stdout);assert p.returncode==0,(name,p.returncode,p.stdout[-2500:]);return p.stdout
flags=['-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-I'+str(S)]
sources=[S/'lift_safe_dispatch.c',S/'lift_safe_producers.c',R/'scripts/t1536/test_producers.c']
run(['gcc',*flags,*sources,'-o',B/'test'],'host-build')
results={}
for mode in ['clean','blocked','abort','blocked-close','failed-close']:results[mode]=run([B/'test',mode],mode).strip()
run(['aarch64-linux-gnu-gcc','-static',*flags,*sources,'-o',B/'test-aarch64'],'aarch64-build')
for mode in results.copy():results['qemu-'+mode]=run(['qemu-aarch64-static',B/'test-aarch64',mode],'qemu-'+mode).strip()
run(['gcc',*flags,'-fsanitize=address,undefined','-fno-omit-frame-pointer',*sources,'-o',B/'test-asan'],'asan-build')
for mode in ['clean','blocked','abort','blocked-close','failed-close']:results['asan-'+mode]=run([B/'test-asan',mode],'asan-'+mode).strip()
cpp=B/'interface.cpp';cpp.write_text('#include "lift_safe_producers.h"\nint main(){return LSP_GRAPHICS!=5;}\n')
run(['g++','-std=c++17','-Werror','-DLIFT_SAFE_DISPATCH=1','-I'+str(S),'-fsyntax-only',cpp],'cpp-interface')
(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
