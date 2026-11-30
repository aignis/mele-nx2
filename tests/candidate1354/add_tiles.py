import json,subprocess,shutil
from pathlib import Path
from build import PREFIX,sha,rep
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);a=ap.parse_args();o=a.stage;src=o/'source'
r=json.loads((o/'native-receipt.json').read_text())
for name in ['backend.cpp','vk_instance.cpp']:
 p=src/name;s=p.read_text()
 if name=='backend.cpp' and 'startup/resources' not in s:
  lines=s.splitlines(True);s=''.join(line+('  VA1354::Dump("startup/resources");\n' if 'next->rasterizer=std::make_unique<Vulkan::Rasterizer>' in line else '') for line in lines)
 elif name=='vk_instance.cpp' and 'vk12_props.driverName.data()' not in s:s=rep(s,'"%s",properties.deviceName.data()','"%s / %s",properties.deviceName.data(),vk12_props.driverName.data()')
 p.write_text(s);row=next(x for x in r['objects'] if Path(x['command'][x['command'].index('-c')+1]).name==name);c=row['command']
 with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
 row.update(source_sha256=sha(p),object_sha256=sha(o/row['member']))
 subprocess.run([PREFIX+'ar','rD',str(o/'libshadps4_videocore_sw2.a'),str(o/row['member'])],check=True)
 print('PASS final',name,flush=True)
(o/'native-receipt.json').write_text(json.dumps(r,indent=2))
plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text());row=next(r for r in plan if r['member'].endswith('tile_manager.cpp.o'));c=row['original_command'].copy();p=Path(c[c.index('-c')+1]);s=p.read_text();original_hash=sha(p)
s=rep(s,'    scratch_pool.push_back({{buffer, allocation}, size, scheduler.CurrentTick()});','    VmaAllocationInfo va_info{};vmaGetAllocationInfo(instance.GetAllocator(),allocation,&va_info);\n    VA1354::Add(uint64_t(buffer),size,0,uint64_t(va_info.deviceMemory),va_info.offset,va_info.size,uint64_t(buffer_ci_unsafe.usage),false,false,"VMA/scratch/no-BDA-usage");\n    scratch_pool.push_back({{buffer, allocation}, size, scheduler.CurrentTick()});')
s=s.replace('vmaDestroyBuffer(instance.GetAllocator(), entry.buffer.first, entry.buffer.second);','VA1354::Retire(uint64_t(static_cast<VkBuffer>(entry.buffer.first)));\n        vmaDestroyBuffer(instance.GetAllocator(), entry.buffer.first, entry.buffer.second);')
p2=src/p.name;p2.write_text('#include "va1354.h"\n'+s);c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(p2);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(o/row['member'])],text=True)
lib=o/'libshadps4_videocore_sw2.a';subprocess.run([PREFIX+'ar','rD',str(lib),str(o/row['member'])],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
r=json.loads((o/'native-receipt.json').read_text());r['objects'].append(dict(member=row['member'],command=c,source_sha256=sha(p2),object_sha256=sha(o/row['member']),original_source=str(p),original_source_sha256=original_hash));r['archive_sha256']=sha(lib);(o/'native-receipt.json').write_text(json.dumps(r,indent=2));print('PASS scratch',sha(lib))
