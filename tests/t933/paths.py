"""Native checks of the actual generated path resolver, without QEMU."""
import argparse,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--delivery',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
s=(a.delivery/'build/sw_libc_shims.c').read_text();start=s.index('static const char *sh_hostpath(');end=s.index('/* returns a host handle',start)
(a.output/'path-body.h').write_text(s[start:end])
project=a.delivery/'project';platform=project/'runtime/switch/source/lift_hle_platform.c'
cmds=[['gcc','-O2','-g','-DME1_HOST_BENCH','-ffunction-sections','-I'+str(project/'runtime/switch/source'),'-c',str(platform),'-o',str(a.output/'platform.o')],['gcc','-O2','-Wl,--gc-sections','-I'+str(a.output),str(ROOT/'tests/t933/path_test.c'),str(a.output/'platform.o'),'-o',str(a.output/'paths')],[str(a.output/'paths')]]
for i,cmd in enumerate(cmds):
 with (a.output/(str(i)+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
(a.output/'commands.json').write_text(json.dumps(cmds,indent=2)+'\n')
print((a.output/'2.log').read_text(),end='')
