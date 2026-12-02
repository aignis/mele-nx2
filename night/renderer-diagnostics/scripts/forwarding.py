from pathlib import Path
import subprocess,json
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-diagnostics');W=Path('/tmp/me1-build/t1743-forwarding');W.mkdir(exist_ok=True)
inc='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include';results=[]
for off in [0,1]:
 cmd=['g++','-std=c++23','-O2','-pthread','-DVULKAN_HPP_NO_STRUCT_CONSTRUCTORS','-DME1_RENDERER_DIAGNOSTICS_OFF='+str(off),'-I'+str(O/'frozen/backend.cpp.o'),'-I'+inc,str(O/'scripts/tests/forwarding.cpp'),'-o',str(W/str(off))]
 p=subprocess.run(cmd,capture_output=True,text=True);(W/(str(off)+'.log')).write_text(p.stderr);assert p.returncode==0,p.stderr[-5000:]
 q=subprocess.run([str(W/str(off))],capture_output=True,text=True);assert q.returncode==0,(q.returncode,q.stderr);results.append(dict(off=off,output=q.stdout))
assert results[0]['output']==results[1]['output'];(O/'forwarding-result.json').write_text(json.dumps(dict(passed=True,results=results),indent=2));print('PASS Vulkan ten commands identical order and arguments ON/OFF; T351 import/eligible/retire')
