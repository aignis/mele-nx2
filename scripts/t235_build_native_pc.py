"""Rebuild native package reader and T171-style capture runner on maintained PC bank."""
from pathlib import Path
from t588_srt_format import serializer,prepare
import json,sys,subprocess,shutil,concurrent.futures
r=Path(__file__).resolve().parents[1];b=Path('/home/icasula/e1-t427-pc-bank');out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);inc=out/'include';shutil.copytree(b/'pc-include',inc)
shutil.copyfile(r/'renderer/switch_videocore/include/t235_shader_package.h',inc/'t235_shader_package.h')
jobs=[];mapping={};uniform=json.loads((b/'uniform-jobs.json').read_text());build=Path('/home/icasula/e3-t5-f952-20261123/build')
for key,relative in [('cache_storage','video_core/cache_storage.cpp'),('pipeline_cache','video_core/renderer_vulkan/vk_pipeline_cache.cpp'),('pipeline_serialization','video_core/renderer_vulkan/vk_pipeline_serialization.cpp')]:
 name,cmd,cwd=next(x for x in uniform if x[0].endswith('/'+relative+'.o'));cmd=[x.replace(str(b/'pc-include'),str(inc)) for x in cmd];cmd[1:1]=['-I'+str(inc)]
 source=Path(cmd[cmd.index('-c')+1]);patched=out/(key+'.cpp')
 if key=='cache_storage':
  subprocess.run(['python3',str(r/'scripts/t235_package_overlay.py'),'--source',str(source),'--output',str(patched)],check=True)
 elif key=='pipeline_serialization':
  text=source.read_text();old='    info.Deserialize(ar);\n\n    fetch_shader_data = spec.fetch_shader_data;';assert text.count(old) in (1,2,3)
  text=text.replace(old,'    info.Deserialize(ar);\n    if(perm_hash_ar!=HashCombine(info.pgm_hash,u64(perm_idx)))return false;\n\n    fetch_shader_data = spec.fetch_shader_data;');patched.write_text(serializer('#include \"common/hash.h\"\n'+text))
 else:
  text=source.read_text();text='#include "t235_shader_package.h"\n#include <chrono>\n'+text
  old='    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);\n    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);'
  current=(r/'renderer/switch_videocore/nro32/src'/relative).read_text();begin=current.index('    const auto t235_start=');end=current.index('    DumpShader(spv',begin);replacement=current[begin:end]
  assert text.count(old) in (1,2);text=text.replace(old,replacement.rstrip())
  text=text.replace('        info.AddBindings(binding);','        if(!T235::package.empty())std::fprintf(stderr,"T235_SPECIALIZATION exact_hit hash=%016llx translate_ns=0 emit_ns=0\\n",(unsigned long long)params.hash);\n        info.AddBindings(binding);')
  patched.write_text(text)
 cmd[cmd.index('-c')+1]=str(patched);cmd[cmd.index('-o')+1]=str(out/(key+'.o'));jobs.append((key,cmd,cwd));mapping[key+'.o']=str(out/(key+'.o'))
flags=json.loads((b/'jobs.json').read_text())['flags'];flags=[x for x in flags if x not in ['-O0','-O1','-O2','-O3','-Os','-Og','-march=native','-Werror'] and not x.startswith('-std=')]
flags[1:1]=['-I'+str(b/'extra'),'-I'+str(r),'-I'+str(b/'pc-include'),'-I'+str(r/'renderer/switch_videocore/abi'),'-stdlib=libc++','-fexperimental-library','-std=gnu++23','-O2','-DNDEBUG','-march=x86-64-v3']
main=(r/'tests/t8b_native/main.cpp').read_text();begin=main.index('  // Alter real backing');end=main.index('  lift_vc_shutdown();',begin)
main=main[:begin]+'  trace("present",lift_vc_present(0,2));\n  trace("present",lift_vc_present(0,3));\n'+main[end:];(out/'main.cpp').write_text(main)
jobs.append(('main',flags+['-c',str(out/'main.cpp'),'-o',str(out/'main.o')],str(build)));mapping['bink_main.o']=str(out/'main.o')
prepare(inc,r,(out/'pipeline_serialization.cpp').read_text(),out/'cache-identity.json')

def go(job):
 name,cmd,cwd=job
 with (out/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f)
 assert p.returncode==0,name
 return name
print(list(concurrent.futures.ThreadPoolExecutor(3).map(go,jobs)),flush=True)
link=json.loads((b/'link-uniform.json').read_text());link=[mapping.get(Path(x).name,x) if x.endswith('.o') else x for x in link];link[link.index('-o')+1]=str(out/'replay')
with (out/'link.log').open('w') as f:subprocess.run(link,cwd=build,stdout=f,stderr=f,check=True)
(out/'commands.json').write_text(json.dumps(jobs+[['link',link,str(build)]],indent=2))
