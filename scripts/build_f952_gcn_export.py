"""Build a coherent old shader compiler from sources, no modern shadPS4 objects."""
import argparse,concurrent.futures,hashlib,json,re,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--dispatch',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--constant',type=Path,required=True);a=p.parse_args()
s=a.source.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);r=Path(__file__).resolve().parents[1]
include=o/'include';(include/'core').mkdir(parents=True,exist_ok=True);(include/'shader_recompiler').mkdir(exist_ok=True)
settings='#pragma once\nstruct E3FrozenCompilerSettings {constexpr bool IsDumpShaders() const{return false;} constexpr bool IsDirectMemoryAccessEnabled() const{return false;}};\ninline constexpr E3FrozenCompilerSettings EmulatorSettings;\n'
(include/'core/emulator_settings.h').write_bytes(settings.encode())
info=(s/'src/shader_recompiler/info.h').read_text();old='T ReadUdReg(u32 ptr_index, u32 dword_offset) const noexcept';assert info.count(old)==1;info=info.replace(old,'T ReadUdReg(u32 ptr_index, u32 dword_offset) const')
old='if (ptr_index != IR::NumScalarRegs) {';assert info.count(old)==1;info=info.replace(old,old+'\n            throw std::runtime_error("indirect guest descriptor read outside frozen inline compiler cut");');info=info.replace('#include <span>','#include <span>\n#include <stdexcept>');(include/'shader_recompiler/info.h').write_bytes(info.encode())
classes=(s/'src/common/logging/classes.h').read_text();names=re.findall(r'constexpr auto (\w+) =',classes)
platform='#include "common/logging/log.h"\n#include <stdexcept>\nnamespace Common {std::string GetCurrentThreadName(){return "E3-f952-compiler";}}\nnamespace Common::Log {\nauto diagnostic=std::make_shared<spdlog::logger>("E3-f952",std::make_shared<spdlog::sinks::stderr_color_sink_mt>());\nstd::unordered_map<std::string_view,std::shared_ptr<spdlog::logger>> ALL_LOGGERS={'+','.join('{Class::'+x+',diagnostic}' for x in names)+'};}\nvoid assert_fail_impl(){throw std::runtime_error("f952 compiler assertion");}\n[[noreturn]] void unreachable_impl(){throw std::runtime_error("f952 compiler unreachable");}\nvoid assert_fail_debug_msg(const char* msg){throw std::runtime_error(msg); }\n'
(o/'compiler_platform.cpp').write_bytes(platform.encode())
flags=(a.preflight/'buffer.rsp').read_text();flags=flags[:flags.index(' /c ')].replace(' /Zs','').replace(' /showIncludes','');flags='/I"'+str(include)+'" /I"'+str(r/'renderer/offscreen')+'" '+flags+' /Gy /Gw'
# Keep the upstream flattening pass; reject SRT roots rather than install host fault recovery
# that would silently substitute zeros for unavailable nonidentity guest pointers.
srt_original=s/'src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'
srt=srt_original.read_text()
def replace_function(text,signature,replacement):
 start=text.index(signature);brace=text.index('{',start);depth=1;end=brace+1
 while depth:
  if text[end]=='{':depth+=1
  elif text[end]=='}':depth-=1
  end+=1
 return text[:start]+replacement+text[end:]
srt=replace_function(srt,'static bool SrtWalkerSignalHandler(', '')
srt=replace_function(srt,'static void GenerateSrtProgram(', 'static void GenerateSrtProgram(Info&, PassInfo& pass_info) { if (!pass_info.srt_roots.empty()) throw std::runtime_error("SRT guest pointers outside frozen inline compiler cut"); }')
(o/'srt_inline_boundary.cpp').write_bytes(srt.encode())
units=[x for x in sorted((s/'src/shader_recompiler').rglob('*.cpp')) if x!=srt_original]+[o/'srt_inline_boundary.cpp',s/'src/video_core/amdgpu/pixel_format.cpp',s/'src/common/number_utils.cpp',s/'src/common/decoder.cpp',o/'compiler_platform.cpp',r/'renderer/offscreen/f952_gcn_export.cpp']
common_hash=hashlib.sha256((settings+info+flags).encode()).hexdigest()
def compile_one(path):
 name=str(path.relative_to(s/'src')).replace(chr(92),'_').replace('/','_') if path.is_relative_to(s/'src') else path.name
 obj=o/(name+'.obj');rsp=o/(name+'.rsp');cmd=['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(rsp)]
 digest=hashlib.sha256(path.read_bytes()+common_hash.encode()).hexdigest();stamp=o/(name+'.sha256');cached=obj.exists() and stamp.exists() and stamp.read_text()==digest
 if not cached:
  rsp.write_bytes((flags+' /c "'+str(path)+'" /Fo"'+str(obj)+'"').encode());proc=subprocess.run(cmd,cwd=o,capture_output=True,text=True);(o/(name+'.txt')).write_text(proc.stdout+proc.stderr)
  if proc.returncode:return dict(source=str(path),command=cmd,exit=proc.returncode,error=(proc.stdout+proc.stderr)[-3500:])
  stamp.write_text(digest)
 return dict(source=str(path),source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),command=cmd,exit=0,cached=cached,object=str(obj),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),response_sha256=hashlib.sha256(rsp.read_bytes()).hexdigest())
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for future in concurrent.futures.as_completed([pool.submit(compile_one,x) for x in units]):
  item=future.result();results.append(item)
  if item['exit']:print(item['source'],item['error'],flush=True)
  elif len(results)%8==0:print('compiled',len(results),'/',len(units),flush=True)
(o/'compile-results.json').write_text(json.dumps(sorted(results,key=lambda x:x['source']),indent=2))
if any(x['exit'] for x in results):raise RuntimeError('old compiler source failed')
b=Path('C:/src/shadPS4/build');libs=[b/'externals/sirit/src/sirit.lib',b/'_deps/fmt-build/fmt.lib',b/'externals/spdlog/spdlog.lib',b/'externals/xxhash.lib',b/'externals/zydis/Zydis.lib',b/'externals/zydis/zycore/Zycore.lib']
cmd=['C:/Program Files/LLVM/bin/clang++.exe',*[x['object'] for x in results],*[str(x) for x in libs],'-o',str(o/'f952-gcn-export.exe'),'-Wl,/OPT:REF,/OPT:ICF'];proc=subprocess.run(cmd,cwd=o,capture_output=True,text=True);(o/'link.txt').write_text(proc.stdout+proc.stderr)
if proc.returncode:raise RuntimeError(proc.stdout+proc.stderr)
command=[str(o/'f952-gcn-export.exe'),str(a.request.resolve()),str(a.constant.resolve()),str(a.dispatch.resolve())];proc=subprocess.run(command,cwd=o,capture_output=True,text=True,timeout=60);(o/'run.txt').write_text(proc.stdout+proc.stderr)
files=[Path(__file__),r/'renderer/offscreen/f952_gcn_export.cpp',*libs,include/'core/emulator_settings.h',include/'shader_recompiler/info.h',o/'compiler_platform.cpp',srt_original,o/'srt_inline_boundary.cpp',o/'f952-gcn-export.exe',a.request.resolve(),a.constant.resolve(),a.dispatch.resolve()]
manifest=dict(source_revision='f952ac205b8b31f52e47c37a15e0b22b9558f2aa',profile=dict(SPIRV='1.6',subgroup_size=32,needs_buffer_offsets=False,direct_memory_access=False),compile_results=results,link_command=cmd,run_command=command,exit=proc.returncode,output=proc.stdout+proc.stderr,files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files]);(o/'results.json').write_text(json.dumps(manifest,indent=2));print(proc.stdout,proc.stderr);proc.check_returncode()
