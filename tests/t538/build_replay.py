from pathlib import Path
import json,subprocess,shutil
r=Path(__file__).resolve().parents[2];out=r/'out/t538';out.mkdir(parents=True,exist_ok=True)
bank=Path('/home/icasula/e1-t427-pc-bank/t529/after');build='/home/icasula/e3-t5-f952-20261123/build'
commands=json.loads((bank/'commands.json').read_text()); link=commands[-1]; mapping={}
inc=out/'include/video_core';inc.mkdir(parents=True,exist_ok=True)
shutil.copy2('/home/icasula/e3-t529-nro49-build/tree/video_core/cache_storage.h',inc/'cache_storage.h')
headers=['-I'+str(out/'include'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),'-I'+str(bank/'include')]
base=next(c for c in commands[:-1] if Path(c[c.index('-c')+1]).name=='vk_pipeline_cache.cpp')
provenance=json.loads(Path('/home/icasula/e3-t409-shepard-pc/bank/t435/provenance.json').read_text())
jobs=[]
for name in ['cache_storage.cpp','vk_pipeline_serialization.cpp','vk_pipeline_cache.cpp','backend.cpp']:
 c=list(base if name!='backend.cpp' else next(c for c in commands[:-1] if Path(c[c.index('-c')+1]).name=='backend.cpp'))
 c[1:1]=headers+['-DME1_PC_PIPELINE_CACHE_OVERLAY']
 if name=='backend.cpp':
  source=(r/'renderer/switch_videocore/abi/backend.cpp').read_text()
  source=source.replace('extern "C" void lift_vc_shutdown(){','''extern "C" void lift_vc_shutdown(){
 if(std::getenv("T538_WAIT_SAVE")) {
  const auto limit=T8::Profile::Now()+75000000000ull;
  while(!T521::saves.load() && T8::Profile::Now()<limit) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  char status[512];lift_vkpc_format(status,sizeof status);std::fprintf(stderr,"T538_SAMPLER %s\\n",status);
  if(!T521::saves.load())std::abort();
 }
''')
  src=out/name;src.write_text(source);old=next(x for x in link if x==str(bank/'backend.o'))
 elif name=='vk_pipeline_cache.cpp':src=r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan'/name;old=str(bank/'vk_pipeline_cache.cpp.o')
 else:
  src=r/'renderer/switch_videocore/nro32/src/video_core'/('renderer_vulkan/'+name if 'serialization' in name else name)
  old=next(e['output'] for e in provenance if Path(e['source']).name==name)
 c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(out/(name+'.o'));mapping[old]=c[c.index('-o')+1];jobs.append(c)
for c in jobs:
 result=subprocess.run(c,cwd=build,capture_output=True,text=True);Path(c[c.index('-o')+1]+'.log').write_text(result.stdout+result.stderr);print(Path(c[c.index('-c')+1]).name,result.returncode,flush=True);assert result.returncode==0
identity=out/'identity.cpp';identity.write_text('extern "C" const char* lift_session_build(){return "t538-test-build";}')
subprocess.run(['clang++-19','-c',str(identity),'-o',str(out/'identity.o')],check=True)
link=[mapping.get(x,x) for x in link];link.append(str(out/'identity.o'));link[link.index('-o')+1]=str(out/'replay')
result=subprocess.run(link,cwd=build,capture_output=True,text=True);(out/'link.log').write_text(result.stdout+result.stderr);print('link',result.returncode);assert result.returncode==0
(out/'commands.json').write_text(json.dumps(jobs+[link],indent=2))
