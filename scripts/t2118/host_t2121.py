"""T2121: rebuild the complete auxiliary bank with the accredited libc++ toolchain."""
from pathlib import Path
import subprocess,json,hashlib,time,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');W=Path('/tmp/me1-build/t2118-host');W.mkdir(parents=True,exist_ok=True);ROOT=Path('/home/icasula/e3-t5-f952-20261123')
c=json.loads((O/'contract.json').read_text())['command'];cmd=['/usr/bin/clang++-19','-stdlib=libc++','-fexperimental-library',*[x for x in c[1:] if x not in ['-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-fmax-errors=3'] and not x.endswith('.a')]]
cmd.insert(cmd.index('-o'),str(O.parent/'t2107-sharp-fetch/source/renderer/base133/base/shader_recompiler/ir/opcodes.cpp'));cmd[cmd.index('-o')+1]=str(W/'ir_contract');cmd[1:1]=['-DSPDLOG_DISABLE_GLOBAL_LOGGER','-DSPDLOG_FUNCTION=__func__','-DSPDLOG_FWRITE_UNLOCKED'];cmd.extend([str(ROOT/'build/externals/spdlog/libspdlog.a'),str(ROOT/'build/_deps/fmt-build/libfmt.a')])
t=time.monotonic();p=subprocess.run(cmd,capture_output=True,text=True);(O/'t2121-host-compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-1800:]);result=dict(recipe='T2121',command=cmd,compile_exit_code=p.returncode,seconds=time.monotonic()-t,ready=False,scope='AUXILIARY_BASELINE_IR_ONLY')
if p.returncode==0:
 p=subprocess.run([str(W/'ir_contract')],capture_output=True,text=True);(O/'t2121-host-run.log').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr);result['run_exit_code']=p.returncode
 deps=subprocess.check_output(['ldd',str(W/'ir_contract')],text=True);(O/'t2121-host-ldd.log').write_text(deps);result['no_libstdcxx']='libstdc++' not in deps;assert result['no_libstdcxx'];result['binary_sha256']=hashlib.sha256((W/'ir_contract').read_bytes()).hexdigest();shutil.copy2(W/'ir_contract',O/'ir_contract-libcxx')
(O/'t2121-host-result.json').write_text(json.dumps(result,indent=2))
