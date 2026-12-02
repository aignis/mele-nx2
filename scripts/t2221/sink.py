from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2221-runtime-trace');E=O/'contract';h=E/'t2217_trace.h';identity=json.loads((E/'identity.json').read_text());assert hashlib.sha256(h.read_bytes()).hexdigest()==identity['sha256']
source=W/'runtime/switch/source/lift_runtime_trace_sink.cpp'
flags=['-std=c++20','-DT2217_TRACE=1','-DLIFT_RUNTIME_TRACE=1','-I'+str(W/'runtime/switch/source'),'-I'+str(E)]
subprocess.run(['g++',*flags,str(source),str(W/'scripts/t2221/test_sink.cpp'),'-o','/tmp/t2221-sink-test'],check=True);subprocess.run(['/tmp/t2221-sink-test'],check=True)
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++',*flags,'-D__SWITCH__','-I/opt/devkitpro/libnx/include','-mcpu=cortex-a78c+crypto','-c',str(source),'-o','/tmp/me1-build/t2221/lift_runtime_trace_sink.o'];subprocess.run(cmd,check=True)
print('SHARED_SINK_PASS_HOST_AND_SWITCH',flush=True)
