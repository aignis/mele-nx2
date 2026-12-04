from pathlib import Path
import subprocess,time,json,importlib.util
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3080');O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3080/trigger');B.mkdir(parents=True,exist_ok=True)
cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(W/'renderer/base133/layers/01'),str(W/'scripts/t3080/trigger.cpp'),*[str(W/'runtime/switch/source/t2736'/p) for p in ['capture.cpp','profile.cpp','cpu_sample.cpp']],'-o',str(B/'trigger')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'trigger-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'trigger')],cwd=B,capture_output=True,text=True,timeout=60);(O/'trigger.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('r',W/'scripts/t3077/read.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
f=max((B/'sdmc:/switch').glob('*.partial'),key=lambda p:p.stat().st_mtime_ns);x=r.read(f);assert x['submits']==2 and {p['frame'] for p in x['rows']}=={8} and [p['ticket'] for p in x['rows']]==[101,102];(O/'trigger-analysis.json').write_text(json.dumps(x,indent=2));print('PASS explicit trigger frame8 tickets101/102 scene bound same sealed epoch')
