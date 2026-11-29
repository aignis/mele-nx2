"""Run existing HLE contracts with current production includes on Linux."""
from pathlib import Path
import json, subprocess, hashlib, importlib.util
R=Path(__file__).resolve().parents[2];O=R/'out/t1173/contracts';O.mkdir(parents=True,exist_ok=True)
def run(cmd,log):
 p=subprocess.run([str(x) for x in cmd],text=True,capture_output=True,timeout=90)
 (O/log).write_text(p.stdout+p.stderr);assert p.returncode==0, str(O/log)
 return p.stdout
cc=['gcc','-std=gnu11','-D_GNU_SOURCE','-pthread','-O2','-fno-builtin','-I'+str(R/'runtime/bare'),'-I'+str(R/'runtime/switch/source')]
support=O/'hooks.c';support.write_text('#include <stdint.h>\n__attribute__((weak)) void me1_memcpy_note(uint64_t n) {(void)n;}\n')
libc=R/'runtime/bare/libc_shims.c';report=[]
for fixture in ['libc_contract','wcs_contract','wprintf_test','pad_contract','sleep_contract','fios_contract','libm_test']:
 exe=O/fixture;source=R/'tests/hle'/(fixture+'.c')
 inputs=[source,R/'runtime/bare/libm_shims.c'] if fixture=='libm_test' else [source,libc,support]
 flags=['-DME1_FIOS_TEST'] if fixture=='fios_contract' else []
 cmd=cc+flags+list(map(str,inputs))+['-lm','-o',str(exe)];run(cmd,fixture+'-build.log')
 cases=['']
 if fixture=='libc_contract':
  spec=importlib.util.spec_from_file_location('cases',R/'tools/check_hle_libc.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);cases=m.CASES
 for case in cases:
  text=run([exe]+([case] if case else []),fixture+'-'+case+'.log');report.append(dict(fixture=fixture,case=case,status='PASS'));print(fixture,case,'PASS',flush=True)
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',cases=report,libc_sha256=hashlib.sha256(libc.read_bytes()).hexdigest()),indent=2)+'\n')
