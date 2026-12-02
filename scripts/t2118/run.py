"""Compile baseline IR without changing its API; record existing regression anchors."""
from pathlib import Path
import subprocess,json,hashlib,time,sys
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');OLD=O.parent/'t2107-sharp-fetch';R=OLD/'source';W=Path('/tmp/me1-build/t2118');W.mkdir(parents=True,exist_ok=True)
command=next(r['command'] for r in json.loads((OLD/'commands.json').read_text()) if r['label']=='boundary-host-compile')
a=command.index('-c') if '-c' in command else -1
# Use only compiler flags, excluding the previous fixture and its output.
flags=[];skip=False
for x in command[1:]:
    if skip: skip=False;continue
    if x in ['-c','-o']:skip=True;continue
    if x.endswith(('.cpp','.o')) or 'upstream-overlay' in x or 'xbyak' in x:continue
    flags.append(x)
cmd=['g++',*flags,str(O/'ir_contract.cpp'),*[str(R/'renderer/base133/base/shader_recompiler/ir'/n) for n in ['value.cpp','microinstruction.cpp','type.cpp']],'/home/icasula/e3-t5-f952-20261123/build/externals/spdlog/libspdlog.a','-Wl,--gc-sections','-pthread','-o',str(W/'ir_contract')]
t=time.monotonic();p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-2000:]);result=dict(command=cmd,compile_exit_code=p.returncode,seconds=time.monotonic()-t,ready=False,scope='BASELINE_IR_CONTRACT_ONLY_NO_CANDIDATE_SHIM')
if p.returncode==0:
 p=subprocess.run([str(W/'ir_contract')],capture_output=True,text=True);(O/'run.log').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr);result['run_exit_code']=p.returncode
(O/'contract.json').write_text(json.dumps(result,indent=2))
