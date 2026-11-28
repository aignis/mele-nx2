from pathlib import Path
import json,subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t751/build';out.mkdir(parents=True,exist_ok=True)
p=Path('/home/icasula/e2-t721-pc-runtime/out/t721');j=next(x for x in json.loads((p/'rebuild-results.json').read_text()) if x['source'].endswith('/vk_rasterizer.cpp'))
src=Path(j['source']).read_text();start=src.index('void Rasterizer::DispatchDirect()');end=src.index('void Rasterizer::DispatchIndirect',start);part=src[start:end]
needle='    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);';assert part.count(needle)==1
part=part.replace(needle,(r/'tests/t740/capture.inc').read_text().replace('if(pass>=10)return;', 'if(pass>=45)return;')+'\n snapshot("pre");\n'+needle+'\n snapshot("post");')
src=src[:start]+part+src[end:];src='#include "t8_guest_memory.h"\n'+src;(out/'rasterizer.cpp').write_text(src)
cmd=[str(out/'rasterizer.cpp') if x==j['source'] else str(out/'rasterizer.o') if x==j['object'] else str(out/'rasterizer.d') if x==str(Path(j['object']).with_suffix('.d')) else x for x in j['command']];(out/'compile.json').write_text(json.dumps(cmd))
with (out/'compile.log').open('w') as log:c=subprocess.run(cmd,stdout=log,stderr=log)
print('COMPILE',c.returncode,flush=True);assert c.returncode==0
cmd=json.loads((p/'link-command.json').read_text());cmd=[str(out/'rasterizer.o') if x==j['object'] else str(out/'lift-host') if x==str(p/'lift-host') else '-Wl,-Map='+str(out/'lift-host.map') if x.startswith('-Wl,-Map=') else x for x in cmd];(out/'link.json').write_text(json.dumps(cmd))
with (out/'link.log').open('w') as log:c=subprocess.run(cmd,stdout=log,stderr=log)
print('LINK',c.returncode,flush=True);assert c.returncode==0
