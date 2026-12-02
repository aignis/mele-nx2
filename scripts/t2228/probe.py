from pathlib import Path
import subprocess,sys,json,shutil
r=Path(sys.argv[1]);o=Path('/mnt/v/masseffect/me1-sw2/out/t2228-capacity');o.mkdir(exist_ok=True);w=Path('/tmp/me1-build/t2228');w.mkdir(exist_ok=True,parents=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
header=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','a6d26d854233fb85495d9f2f00f38d5c115bff9e:renderer/base133/layers/01/t2217_trace.h']);(w/'t2217_trace.h').write_bytes(header)
cmd=['clang++-19','-std=c++23','-O2','-DT2217_TRACE=1','-I'+str(w),str(r/'scripts/t2228/read_capacity.cpp'),'-o',str(w/'probe')];subprocess.run(cmd,check=True)
p=subprocess.run([str(w/'probe')],text=True,capture_output=True,check=True);(o/'read-capacity.log').write_text(p.stdout);print(p.stdout,end='');(o/'command.json').write_text(json.dumps(cmd,indent=2)+'\n')
