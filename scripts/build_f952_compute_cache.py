"""Compile the f952 compute-cache closure in isolation; no modern video_core objects."""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--adapt',action='store_true');p.add_argument('--link',action='store_true');a=p.parse_args();r=Path(__file__).resolve().parents[1];s=r/'out/e3-nonsparse-source/coherent';o=a.out.resolve();assert r/'out' in o.parents;o.mkdir(parents=True,exist_ok=True)
generated=[]
if a.adapt:
 from f952_compute_cache_overlay import generate
 inc,generated=generate(r,s,o)
flags=(r/'out/e3-nonsparse-domain32/buffer.rsp').read_text();flags=flags[:flags.index(' /c ')].replace(' /Zs','').replace(' /showIncludes','')+' /Gy /Gw'
units=[*sorted((s/'src/video_core/buffer_cache').glob('*.cpp')),*sorted((s/'src/video_core/texture_cache').glob('*.cpp')),*sorted((s/'src/video_core/renderer_vulkan').glob('*.cpp')),s/'src/video_core/page_manager.cpp',s/'src/video_core/amdgpu/liverpool.cpp']
# Presentation and GLSL compilation are platform adapters, not guest compute implementations.
exclude={'vk_presenter.cpp','vk_swapchain.cpp','vk_shader_hle.cpp','vk_shader_util.cpp','vk_platform.cpp'}
if a.adapt:
 exclude.discard('vk_shader_hle.cpp');exclude.discard('vk_shader_util.cpp');exclude.discard('vk_platform.cpp');exclude.add('vk_pipeline_serialization.cpp')
 flags='/I"'+str(inc)+'" /I"'+str(r/'renderer/offscreen')+'" '+flags+' -imsvcC:/src/shadPS4/externals/glslang -imsvcC:/src/shadPS4/build/externals/glslang/include'
 units=[next((y for y in generated if y.name==x.name),x) for x in units]
units=[x for x in units if x.name not in exclude]
if a.link:
 assert a.adapt
 units += [r/'renderer/offscreen/f952_compute_cache_probe.cpp',r/'renderer/offscreen/f952_compute_platform.cpp',r/'out/e3-gcn-f952-full/compiler_platform.cpp']
 # Rebuild every compiler unit with this exact header closure; SRT remains fail-closed.
 srt=s/'src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'
 units += [x for x in sorted((s/'src/shader_recompiler').rglob('*.cpp')) if x!=srt]
 units += [r/'out/e3-gcn-f952-full/srt_inline_boundary.cpp',s/'src/video_core/amdgpu/pixel_format.cpp',s/'src/common/number_utils.cpp',s/'src/common/decoder.cpp',s/'src/common/spin_lock.cpp',s/'src/common/recursive_lock.cpp',s/'src/video_core/amdgpu/tiling.cpp',s/'src/video_core/amdgpu/regs.cpp']
def one(src):
 name=(str(src.relative_to(s/'src')) if src.is_relative_to(s/'src') else src.name).replace('\\','_').replace('/','_');obj=o/(name+'.obj');rsp=o/(name+'.rsp');rsp.write_text(flags+' /c "'+str(src)+'" /Fo"'+str(obj)+'"');cmd=['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(rsp)];proc=subprocess.run(cmd,capture_output=True,text=True);log=proc.stdout+proc.stderr;(o/(name+'.txt')).write_text(log,encoding='utf-8');return dict(source=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),command=cmd,exit=proc.returncode,object=str(obj),errors=[x for x in log.splitlines() if 'error:' in x][:3])
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(one,units):
  rows.append(row);print(Path(row['source']).name,row['exit'],row['errors'][:1],flush=True);(o/'compile-results.json').write_text(json.dumps(rows,indent=2))
print('COMPILE',sum(x['exit']==0 for x in rows),'/',len(rows))
if any(x['exit'] for x in rows):raise RuntimeError('coherent compile closure failed; no link accepted')
if a.link:
 b=Path('C:/src/shadPS4/build');lines=(b/'build.ninja').read_text().splitlines();index=next(i for i,l in enumerate(lines) if l.startswith('build shadps4.exe:'));libs=next(l.strip().split(' = ',1)[1] for l in lines[index+1:] if l.startswith('  LINK_LIBRARIES = '));libs=libs.replace('$:',':')
 # Only external libraries and system imports; never any original app/video_core archive.
 assert 'shadps4.dir' not in libs and 'upstream.lib' not in libs
 libs+=' \"'+str(b/'externals/glslang/glslang/glslang.lib')+'\"'
 rsp=o/'link.rsp';rsp.write_text('/OUT:"'+str(o/'compute-cache.exe')+'" /SUBSYSTEM:CONSOLE /OPT:REF /OPT:ICF /MAP:"'+str(o/'compute-cache.map')+'" '+' '.join('"'+x['object']+'"' for x in rows)+' '+libs)
 cmd=['C:/Program Files/LLVM/bin/lld-link.exe','@'+str(rsp)];p=subprocess.run(cmd,cwd=b,capture_output=True,text=True);(o/'link.txt').write_text(p.stdout+p.stderr);print('LINK',p.returncode,p.stdout[-1600:],p.stderr[-1600:]);p.check_returncode()

