from pathlib import Path
import json
R=Path.cwd(); S=R/'scripts/t1756'; B=json.loads((R/'scripts/t1749/inputs.json').read_text()); G=S/'generated';G.mkdir(exist_ok=True)
changes={}
for key,f in B['files'].items():
 p=Path(f['git_path']) if f['project'] else None
 if not p or p.name not in ('backend.cpp','t351_host_import.h'):continue
 data=(R/p).read_bytes()
 if p.name=='backend.cpp':
  old=b'c.gpu->WaitGpuIdle();\n  output_buffer(c,index,"present",true);'
  assert data.count(old)==1
  data=data.replace(old,b'c.gpu->WaitGpuIdle();\n  RendererLab1756::ApplyBoundary();\n  output_buffer(c,index,"present",true);')
  data=b'#include "renderer_lab_impl.h"\n'+data
 else:
  old=b' for(auto r:local){ranges.push_back(VkMappedMemoryRange{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,imported.mem,r.offset,r.size});bytes+=r.size;}\n'
  assert data.count(old)==1
  data=data.replace(old,old+b' RendererLab1756::RetainUncertified(local.size(),bytes);\n')
  data=b'#include "renderer_lab_state.h"\n'+data
 dest=G/p.parent.name/p.name;dest.parent.mkdir(exist_ok=True);dest.write_bytes(data);changes[key]=dest.relative_to(R).as_posix()
(G/'.gitattributes').write_text('* -text\n')
(S/'changes.json').write_text(json.dumps(changes,indent=2))
print('changed snapshots',len(changes))
