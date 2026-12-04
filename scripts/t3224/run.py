import subprocess,json,time,hashlib
from pathlib import Path
repo=Path(__file__).resolve().parents[2];src=repo/'runtime/switch/source';out=Path('/mnt/v/masseffect/me1-sw2/out/t3224')/str(time.time_ns());out.mkdir(parents=True)
commands=[['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(src),'-c',str(src/'lift_capture_exit.c'),'-o',str(out/'exit.o')],['c++','-std=c++23','-pthread','-I'+str(src),str(repo/'scripts/t3224/fixture.cpp'),str(src/'t3187_frame.cpp'),str(out/'exit.o'),'-Wl,--wrap=fopen','-Wl,--wrap=fflush','-Wl,--wrap=fclose','-o',str(out/'bank')]]
for cmd in commands:
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
cases=[]
for order in ('frame-first','others-first'):
 for mode in ('success','path','open','write','flush','close','first'):
  d=out/(order+'-'+mode);d.mkdir();p=subprocess.run([str(out/'bank'),str(d),mode,order],capture_output=True,text=True);(d/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;cases.append(p.stdout.strip())
result=dict(result='PASS',cases=cases,source_sha256=hashlib.sha256((src/'t3187_frame.cpp').read_bytes()).hexdigest(),limits=['Real frame writer and exit controller; seven other streams represented by durable FILEs','Thread CPU endpoints and session identity/path providers mocked; no real HUD, SDK, NRO or launcher run'])
(out/'receipt.json').write_text(json.dumps(result,indent=2));(out.parent/'latest.json').write_text(json.dumps(dict(receipt=str(out/'receipt.json'))));print('PASS',len(cases),out)
