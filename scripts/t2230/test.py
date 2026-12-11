from pathlib import Path
import subprocess,sys,json,shutil
r=Path(sys.argv[1]);o=Path('/mnt/v/masseffect/me1-sw2/out/t2230-trace');o.mkdir(exist_ok=True);w=Path('/tmp/me1-build/t2230');w.mkdir(exist_ok=True,parents=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
rows=[]
for mode in ['absent','0','1']:
 cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(r/'renderer/base133/layers/01'),str(r/'scripts/t2230/test.cpp'),'-o',str(w/('test-'+mode))]
 if mode!='absent':cmd+=['-DT2217_TRACE='+mode]
 subprocess.run(cmd,check=True);p=subprocess.run([str(w/('test-'+mode))],text=True,capture_output=True,check=True,timeout=60);(o/('test-'+mode+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(mode=mode,command=cmd,result=p.stdout.strip()))
(o/'tests.json').write_text(json.dumps(rows,indent=2)+'\n');print(rows[-1]['result'])
