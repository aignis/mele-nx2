"""Selection matrix only; does not execute the blocked paired bridge."""
from pathlib import Path
import subprocess,json,hashlib
H=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t1816');O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp');E=Path('/home/icasula/e2-t1173-hle-indexed')
s=(E/'tests/e2_t7d/map.c').read_text();i=s.index('int main(void)');s=s[:i]+'''int main(void){
 setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_TIER2");unsetenv("ME1_FAST_MEMCMP");CHECK(!lift_patch_imports());
 uintptr_t baseline[12];for(unsigned i=0;i<12;i++)baseline[i]=lift_fast_tbl[i];
 CHECK(!baseline[7]);
 const char *invalid[]={"","0","01","10","true","1 "," 1","-1","2"};
 for(unsigned k=0;k<sizeof(invalid)/sizeof(*invalid);k++){setenv("ME1_FAST_MEMCMP",invalid[k],1);CHECK(!lift_patch_imports());for(unsigned i=0;i<12;i++)CHECK(lift_fast_tbl[i]==baseline[i]);}
 setenv("ME1_FAST_MEMCMP","1",1);CHECK(!lift_patch_imports());
 for(unsigned i=0;i<12;i++)if(i!=7)CHECK(lift_fast_tbl[i]==baseline[i]);
 extern uint64_t lift_fast_memcmp(uint8_t*,uint64_t,uint64_t,uint64_t);CHECK(lift_fast_tbl[7]==(uintptr_t)lift_fast_memcmp);CHECK(!(lift_fast_tbl[7]&3));
 setenv("ME1_FAST_HLE","0",1);CHECK(!lift_patch_imports());CHECK(!lift_fast_hle_enabled);
 setenv("ME1_FAST_HLE","1",1);unsetenv("ME1_FAST_MEMCMP");CHECK(!lift_patch_imports());CHECK(!lift_fast_tbl[7]);
 setenv("ME1_FAST_TIER2","1",1);CHECK(!lift_patch_imports());for(unsigned i=5;i<12;i++)CHECK(lift_fast_tbl[i]);
 puts("SELECTOR_MATRIX_PASS default/off/exact1/invalid/global-veto/tier2-compatibility other11unchanged untagged");return 0;}
''';(H/'selector.c').write_text(s)
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-I'+str(H/'include'),'-I'+str(E/'runtime/bare'),'-I'+str(E/'runtime/switch/source'),'-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final',str(H/'selector.c'),str(H/'candidate-lift_dispatch.c'),str(E/'runtime/switch/source/lift_fast_libc.c'),'-Wl,--gc-sections','-o',str(B/'selector')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'selector-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
p=subprocess.run(['qemu-aarch64-static',str(B/'selector')],capture_output=True,text=True,timeout=20);(O/'selector.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(O/'selector-results.json').write_text(json.dumps({'returncode':p.returncode,'stdout':p.stdout,'command':cmd,'executable_sha256':hashlib.sha256((B/'selector').read_bytes()).hexdigest(),'scope':'INITIALIZER_ONLY_NOT_PAIRED_BRIDGE'},indent=2)+'\n');print(p.stdout)
