"""Build and execute the three real passes with T2121's accredited toolchain."""
from pathlib import Path
import subprocess,json,time,hashlib,shutil,sys
variant='cfg' if '--cfg' in sys.argv else ('readlane' if '--readlane' in sys.argv else 'base')
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');C=O/'candidate';R=O.parent/'t2107-sharp-fetch/source/renderer/base133/base';W=Path('/tmp/me1-build/t2118-pipeline');W.mkdir(parents=True,exist_ok=True)
cmd=json.loads((O/'t2121-host-result.json').read_text())['command'];flags=[];skip=False
for x in cmd[1:]:
 if skip:skip=False;continue
 if x=='-o':skip=True;continue
 if x.endswith(('.cpp','.a')):continue
 flags.append(x)
names=['value.cpp','microinstruction.cpp','type.cpp','opcodes.cpp','basic_block.cpp','ir_emitter.cpp','passes/resource_discover_pass.cpp','passes/flatten_extended_userdata_pass.cpp','passes/resource_patching_pass.cpp']
if variant in ['readlane','cfg']:names.append('passes/readlane_elimination_pass.cpp')
sources=[]
for n in names:
 p=Path('shader_recompiler/ir')/n;sources.append(str(C/p if (C/p).exists() else R/p))
(O/'pipeline_hooks.h').write_text('#pragma once\n#include "common/types.h"\nvoid T2118ObserveRead(u64,u64);\n#define T2118_SRT_OBSERVER(a,n) T2118ObserveRead(a,n)\n')
cmd=[cmd[0],'-I'+str(C),*flags,'-include',str(O/'pipeline_hooks.h'),str(O/('pipeline_cfg.cpp' if variant=='cfg' else ('pipeline_readlane.cpp' if variant=='readlane' else 'pipeline_cases.cpp'))),str(O/'host_support.cpp'),*sources,'/home/icasula/e3-t5-f952-20261123/build/externals/spdlog/libspdlog.a','/home/icasula/e3-t5-f952-20261123/build/_deps/fmt-build/libfmt.a','-o',str(W/'pipeline')]
t=time.monotonic();p=subprocess.run(cmd,capture_output=True,text=True);(O/('pipeline-'+variant+'-host-compile.log')).write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-3500:]);result=dict(recipe='T2121',command=cmd,compile_exit_code=p.returncode,seconds=time.monotonic()-t,ready=False,scope='REAL_THREE_PASS_FIXTURE_NOT_FULL_RENDERER')
if p.returncode==0:
 p=subprocess.run([str(W/'pipeline')],capture_output=True,text=True,timeout=30);(O/('pipeline-'+variant+'-host-run.log')).write_text(p.stdout+p.stderr);print('run',p.returncode,p.stdout+p.stderr);result['run_exit_code']=p.returncode
 deps=subprocess.check_output(['ldd',str(W/'pipeline')],text=True);(O/('pipeline-'+variant+'-host-ldd.log')).write_text(deps);result['no_libstdcxx']='libstdc++' not in deps;assert result['no_libstdcxx'];result['binary_sha256']=hashlib.sha256((W/'pipeline').read_bytes()).hexdigest();shutil.copy2(W/'pipeline',O/('real-pipeline-'+variant+'-libcxx'))
(O/('pipeline-'+variant+'-host-result.json')).write_text(json.dumps(result,indent=2))
