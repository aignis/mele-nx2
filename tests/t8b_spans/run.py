"""Compile the real submit entry with a fake GPU and ASan/UBSan in ext4."""
from pathlib import Path
import subprocess,json
project=Path(__file__).resolve().parents[2];out=Path.home()/'e3-t8b-spans-tests-20261123';out.mkdir(exist_ok=True)
cmd=['clang++-19','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-DT8B_SUBMIT_TEST','-I'+str(project/'tests/t8b_spans'),'-I'+str(project/'renderer/switch_videocore/abi'),str(project/'renderer/switch_videocore/abi/backend.cpp'),str(project/'tests/t8b_spans/test_backend.cpp'),'-o',str(out/'test_backend')]
results=[]
for label,command in [('compile',cmd),('test',[str(out/'test_backend')])]:
 p=subprocess.run(command,capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);results.append(dict(command=command,exit=p.returncode));(out/'results.json').write_text(json.dumps(results,indent=2));print(label,p.returncode,p.stdout,flush=True)
 if p.returncode:print(p.stderr);raise SystemExit(p.returncode)
