from pathlib import Path
import subprocess
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3227');O.mkdir(exist_ok=True)
s=(W/'scripts/t3225/bank.py').read_text().replace('out/t3225','out/t3227').replace('/tmp/me1-build/t3225','/tmp/me1-build/t3227')
insert=r'''
worker=(Path('WORKER_SOURCE')).read_text();stubs=S/'scripts/t3213/stubs.cpp';body=stubs.read_text();body='\n'.join(l for l in body.splitlines()if 'extern "C" int lift_threads_frame_one' not in l);body='#include <cstdint>\nextern "C" uint64_t bank_wall();\n'+body
body=body.replace('*p={7,ticks,31250000,wall,','*p={7,ticks,31250000,bank_wall(),').replace('*p={7,7,1,frame_ticks,31250000,frame_wall,frame_wall,','*p={7,7,1,frame_ticks,31250000,bank_wall(),bank_wall(),');stubs.write_text(body+'\n'+worker)
(S/'runtime/switch/source/t3192_registry.h').write_bytes(subprocess.check_output(G+['show','7cb1c622:runtime/switch/source/t3192_registry.h']))
fixture=S/'scripts/t3213/fixture.cpp';body=fixture.read_text();body=body.replace('extern "C" void bank_event_cut(){','extern "C" void bank_worker_interval();\nextern "C" void bank_event_cut(){bank_worker_interval();');body=body.replace('void Gpu::Drain(unsigned stop){','static auto bank_cp_thread=std::this_thread::get_id();\nvoid Gpu::Drain(unsigned stop){assert(std::this_thread::get_id()==bank_cp_thread);');fixture.write_text(body)
'''.replace('WORKER_SOURCE',str(W/'scripts/t3227/worker.cpp'))
# Insert into the generated runner, after real session source edits and before compilation.
s=s.replace("fixture.write_text(body)\n'''", "fixture.write_text(body)\n"+insert+"\n'''")
s=s.replace('W=Path(__file__).resolve().parents[2]','W=Path('+repr(str(W))+')')
p=O/'session-runner.py';p.write_text(s);subprocess.run(['python3',str(p)],check=True)



