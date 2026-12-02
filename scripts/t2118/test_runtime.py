from pathlib import Path
import subprocess,json,hashlib,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');OLD=O.parent/'t2107-sharp-fetch';R=OLD/'source';W=Path('/tmp/me1-build/t2118');W.mkdir(parents=True,exist_ok=True)
deps=next(r['command'] for r in json.loads((OLD/'commands.json').read_text()) if r['label']=='boundary-host-compile')
cmd=['g++','-std=c++23','-O1','-DNDEBUG','-D__SWITCH__','-Wno-attributes','-I'+str(O/'candidate'),'-I'+str(R/'renderer/base133/layers/02'),'-I'+str(R/'renderer/base133/base'),*[x for x in deps if x.startswith('-I') and '/home/' in x and 'xbyak' not in x],str(O/'runtime_cases.cpp'),'-o',str(W/'runtime_cases')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'runtime-compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-1600:]);result=dict(command=cmd,compile_exit_code=p.returncode,ready=False,scope='CANDIDATE_RUNTIME_ONLY_NOT_FULL_PIPELINE')
if p.returncode==0:
 p=subprocess.run([str(W/'runtime_cases')],capture_output=True,text=True);(O/'runtime-run.log').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr);result['run_exit_code']=p.returncode
(O/'runtime-result.json').write_text(json.dumps(result,indent=2))
