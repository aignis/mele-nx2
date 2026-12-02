"""Run unchanged gcn_srt_reads against extracted standalone runtime, not candidate pipeline."""
from pathlib import Path
import subprocess,json,hashlib,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2112-portable-sharp-fetch'); R=O.parent/'t2107-sharp-fetch/source'; W=Path('/tmp/me1-build/t2112'); sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# Files are exported from the pinned integration commit, avoiding worktree aliases.
repo='/mnt/v/masseffect/me1-sw2';base='17feab403969d90aca6a0e206d6b1325fe2f4a70'; prefix='third_party/shadps4_shader/'
def blob(p): return subprocess.check_output(['git','-C',repo,'show',base+':'+prefix+p])
for p in ['src/shader_recompiler/ir/passes/srt.h','src/common/types.h','src/common/arch.h','tests/srt_reads.cpp']:
    data=blob(p); d=O/'reference'/p;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(data)
p='src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'; data=blob(p).decode();runtime=data[data.index('namespace Shader {\n\nSrtDirectMemory'):];runtime=runtime.replace('ImageAddressCheck g_image_address_check;\n',''); constant=next(line for line in blob('src/shader_recompiler/resource.h').decode().splitlines() if 'NUM_USER_DATA_REGS =' in line); runtime=runtime.replace('namespace Shader {', 'namespace Shader {\n'+constant,1); target=O/'reference/runtime.cpp';target.write_text('#include <algorithm>\n#include <cstring>\n#include "shader_recompiler/ir/passes/srt.h"\n'+runtime)
cmd=['g++','-std=c++23','-O2','-DNDEBUG','-I'+str(O/'reference/src'),str(O/'reference/tests/srt_reads.cpp'),str(target),'-o',str(W/'gcn_srt_reads')]
deps=next(r['command'] for r in json.loads((O.parent/'t2107-sharp-fetch/commands.json').read_text()) if r['label']=='boundary-host-compile')
cmd[1:1]=[x for x in deps if x.startswith('-I') and '/home/' in x and 'xbyak' not in x]
p=subprocess.run(cmd,capture_output=True,text=True); (O/'gcn_srt_reads.compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-1800:]);result=dict(base_commit=base,command=cmd,compile_exit_code=p.returncode,runtime_transformation='Extract namespace Shader runtime; omit unused ImageAddressCheck global; add includes',runtime_sha256=sha(target),test_sha256=sha(O/'reference/tests/srt_reads.cpp'),scope='STANDALONE_REFERENCE_ONLY_NOT_CANDIDATE_PIPELINE',ready=False)
if p.returncode==0:
    p=subprocess.run([str(W/'gcn_srt_reads')],capture_output=True,text=True);(O/'gcn_srt_reads.run.log').write_text(p.stdout+p.stderr);result.update(run_exit_code=p.returncode,output=p.stdout+p.stderr);print(p.stdout+p.stderr)
(O/'gcn_srt_reads.json').write_text(json.dumps(result,indent=2))
