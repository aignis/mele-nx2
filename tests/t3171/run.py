from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];b=r/'tests/t3171';o=Path('/mnt/v/masseffect/me1-sw2/out/t3171');o.mkdir(exist_ok=True)
src=r/'runtime/switch/source/runtime_lift.c';s=src.read_text();start=s.rindex('    lift_rumble_shutdown();');end=s.index('    return 0;',start)+len('    return 0;');epilogue=s[start:end]
(o/'normal_epilogue.inc').write_text('static int normal_epilogue(void){\n'+epilogue+'\n}\n')
cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-DLIFT_VIDEOCORE','-I'+str(o),str(b/'fixture.c'),'-o',str(o/'fixture')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
p=subprocess.run([str(o/'fixture')],capture_output=True,text=True);(o/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(o/'receipt.json').write_text(json.dumps({'status':'PASS_CONTRACT_BANK','source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'epilogue_sha256':hashlib.sha256(epilogue.encode()).hexdigest(),'command':cmd,'stdout':p.stdout,'limits':['Real runtime epilogue extracted; capture writes and display simulated','E2 must propagate actual writer errors and all-closed status; current JSON writers only log some close failures','Actual display legibility and return to launcher require final NRO bank/physical run']},indent=2));print(p.stdout)
