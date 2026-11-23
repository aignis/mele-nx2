from pathlib import Path
import argparse, hashlib, json, os, re, subprocess
p=argparse.ArgumentParser(description='Rebuild P0 from the preserved f952 bank; paths are explicit and must match its response files.')
for name in ('bank','helper-dir','shad-root','clang','linker','sdk','msvc'):
 p.add_argument('--'+name, required=True, type=Path)
a=p.parse_args(); root=Path(__file__).resolve().parents[1]; out=root/'out/e2-f952-p0'; out.mkdir(parents=True,exist_ok=True)
sha=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
def run(args, log, cwd=None):
 r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace'); (out/log).write_text(r.stdout+r.stderr,encoding='utf-8'); print(log,r.returncode); r.check_returncode(); return r
# clang and lld must not infer SDK/MSVC from the machine registry.
env=os.environ.copy(); env['INCLUDE']=os.pathsep.join(str(x) for x in [a.msvc/'include',a.sdk/'Include/10.0.26100.0/ucrt',a.sdk/'Include/10.0.26100.0/shared',a.sdk/'Include/10.0.26100.0/um',a.sdk/'Include/10.0.26100.0/winrt']); env['LIB']=os.pathsep.join(str(x) for x in [a.msvc/'lib/x64',a.sdk/'Lib/10.0.26100.0/ucrt/x64',a.sdk/'Lib/10.0.26100.0/um/x64',a.clang.parent.parent/'lib/clang/23/lib/windows'])
for x in env['INCLUDE'].split(os.pathsep)+env['LIB'].split(os.pathsep):
 if not Path(x).is_dir(): raise SystemExit('Missing explicit toolchain directory: '+x)
compile_template=(a.bank/'f952_compute_cache_probe.cpp.rsp').read_text(); link_template=(a.bank/'link.rsp').read_text()
# The preserved bank embeds absolute paths. Refuse silently substituting another revision.
for path in (a.bank, a.shad_root):
 if str(path).replace('/','\\').lower() not in (compile_template+link_template).lower(): raise SystemExit('Response files do not reference supplied path: '+str(path))
rsp=compile_template[:compile_template.rfind(' /c ')]; rsp+=f' /I"{a.helper_dir}" /I"{a.shad_root}/externals/libpng" /I"{a.shad_root}/build/externals/libpng" /c "{root}/renderer/offscreen/e2_f952_p0.cpp" /Fo"{out}/p0.obj" -clang:-H'; (out/'compile.rsp').write_text(rsp)
r=run([a.clang,'@'+str(out/'compile.rsp')],'compile.log'); headers=[]
for line in r.stderr.splitlines():
 m=re.match(r'^\.+ (.+)$',line)
 if m:
  f=Path(m.group(1));
  if f.is_file(): headers.append(f.resolve())
rsp=link_template; rsp=re.sub(r'/OUT:"[^"]+"',lambda m:f'/OUT:"{out}/p0.exe"',rsp); rsp=re.sub(r'/MAP:"[^"]+"',lambda m:f'/MAP:"{out}/p0.map"',rsp); rsp=rsp.replace('"'+str(a.bank/'f952_compute_cache_probe.cpp.obj')+'"','"'+str(out/'p0.obj')+'"'); rsp+=f' "{a.shad_root}/build/externals/libpng/libpng16_static.lib"'; (out/'link.rsp').write_text(rsp)
run([a.linker,'@'+str(out/'link.rsp')],'link.log',a.shad_root/'build')
files=set(headers); files.update([a.clang,a.linker,a.bank/'f952_compute_cache_probe.cpp.rsp',a.bank/'link.rsp',a.helper_dir/'f952_linear_readback.h'])
for name in re.findall(r'"([^"]+\.obj)"',rsp,re.I):
 f=Path(name)
 if f.is_file(): files.add(f.resolve())
# Resolve all explicitly named libraries using link cwd and explicit LIB search path.
for name in re.findall(r'(?i)(?:"([^"]+\.lib)"|(?<!\S)([^\s"]+\.lib))',rsp):
 name=next(x for x in name if x); candidates=[a.shad_root/'build'/name]+[Path(d)/name for d in env['LIB'].split(os.pathsep)]
 for f in candidates:
  if f.is_file(): files.add(f.resolve()); break
 else: raise SystemExit('Unresolved library: '+name)
manifest={'include':env['INCLUDE'],'lib':env['LIB'],'compiler_version':subprocess.check_output([str(a.clang),'--version'],text=True),'linker_version':subprocess.check_output([str(a.linker),'--version'],text=True),'p0_exe_sha256':sha(out/'p0.exe'),'files':{str(f):sha(f) for f in sorted(files,key=str)}}
(out/'dependencies.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8'); print('manifest files',len(files),'exe',manifest['p0_exe_sha256'])
