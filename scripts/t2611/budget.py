from pathlib import Path
import json,subprocess,re
O=Path('/mnt/v/masseffect/me1-sw2/out/t2611');W=Path('/mnt/v/masseffect/me1-sw2/out/t2611/work');d=json.loads((O/'recipe.json').read_text());cmd=next(x['command'] for x in d['units'] if 'texture_cache.cpp.o'==x['unit'].split('__')[-1]).copy()
p=W/'sizes.cpp';p.write_text('#include "video_core/texture_cache/texture_cache.h"\nextern "C" { char t2611_image[sizeof(VideoCore::Image)]; char t2611_sampler[sizeof(VideoCore::Sampler)]; char t2611_pool[sizeof(Common::StableSlotVector<VideoCore::Image>)]; }\n')
cmd[cmd.index('-c')+1]=str(p);cmd[cmd.index('-o')+1]=str(W/'sizes.o');cmd[cmd.index('-MF')+1]=str(W/'sizes.d')
a=subprocess.run(cmd,capture_output=True,text=True);(O/'sizes.log').write_text(a.stdout+a.stderr);assert not a.returncode,a.stderr
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-S',str(W/'sizes.o')],text=True)
sizes={m[3]:int(m[2],16) for line in nm.splitlines() if (m:=re.match(r'([0-9a-f]+) ([0-9a-f]+) . t2611_(\w+)$',line))}
rows=[]
for name,count in [('image',16384),('sampler',65535)]:
 raw=sizes[name]*count;backing=raw if raw<=2097152 else ((raw+2097151)//2097152)*2097152
 meta=count*4+((count+63)//64)*8
 rows.append(dict(pool=name,slots=count,element_bytes=sizes[name],backing_bytes=backing,metadata_requested_bytes=meta,control_bytes=sizes['pool'],maximum_requested_bytes=backing+meta+sizes['pool']))
result=dict(status='TARGET_ABI_BUDGET',source_commit=d['source_commit'],pools=rows,combined_maximum_requested_bytes=sum(x['maximum_requested_bytes'] for x in rows),idle_pool_control_bytes=2*sizes['pool'],idle_dynamic_requested_bytes=0,allocation='Backing and both metadata vectors allocated only on first Insert. Fixed reserve sizes prevent later growth; libstdc++ reserve requests exact element count.',limits=['Allocator rounding/headers/fragmentation excluded; not measured physical peak. Sampler hash map and image payloads not part of slot-pool budget.'])
(O/'budget.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

