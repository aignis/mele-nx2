"""Run directed host tests of the exact committed EOP clock/ring, with sanitizers."""
from pathlib import Path
import subprocess,sys,json,hashlib
C=sys.argv[1];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];C=subprocess.check_output(G+['rev-parse',C],text=True).strip()
B=Path('/tmp/me1-build/t2720-test');B.mkdir(parents=True,exist_ok=True);O=Path('/mnt/v/masseffect/me1-sw2/out/t2720');O.mkdir(exist_ok=True)
for gp in ['renderer/base133/base/video_core/renderer_vulkan/t2720_eop_clock.h','scripts/t2720/test.cpp']:
 p=B/gp;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(G+['show',C+':'+gp]))
rows=[]
for mode,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined'])]:
 cmd=['clang++-19','-std=c++23','-O1','-g',*flags,'-I'+str(B/'renderer/base133/base'),str(B/'scripts/t2720/test.cpp'),'-o',str(B/mode)]
 for phase,c in [('compile',cmd),('run',[str(B/mode)])]:
  p=subprocess.run(c,capture_output=True,text=True);(O/(mode+'-'+phase+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
  rows.append(dict(mode=mode,phase=phase,command=c,returncode=p.returncode));print(mode,phase,'PASS',p.stdout.strip(),flush=True)
(O/'tests.json').write_text(json.dumps(dict(commit=C,commands=rows,limits=['Synthetic GPU availability and ticket sequence; not Vulkan GPU execution','ARM guest reader acquisition still pending']),indent=2))
