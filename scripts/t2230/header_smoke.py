from pathlib import Path
import subprocess,json
r=Path('/mnt/v/masseffect/me1-sw2/out/t2230-trace/source');o=r.parent;w=Path('/tmp/me1-build/t2230');recipe=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2227-trace-switch/recipe.json').read_text());u=next(x for x in recipe['units'] if x['unit']=='backend.cpp.o')
for i,headers in enumerate([['t2217_trace.h','common/types.h'],['common/types.h','t2217_trace.h']]):
 src=w/f'header-order-{i}.cpp';src.write_text(''.join('#include "'+h+'"\n' for h in headers)+'void smoke(){T2217::Emit(T2217::BridgeEnter);}\n')
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2227-trace-switch/source',str(r)).replace('/tmp/me1-build/t2227',str(w)) for x in u['command']];cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(w/f'header-order-{i}.o');cmd[cmd.index('-MF')+1]=str(w/f'header-order-{i}.d')
 p=subprocess.run(cmd,capture_output=True,text=True);(o/f'header-order-{i}.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1500:]
print('PASS Switch header common/types.h both include orders using E2 backend flags')
