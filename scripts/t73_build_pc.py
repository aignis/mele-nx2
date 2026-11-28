from pathlib import Path
import json,shutil,subprocess,concurrent.futures
r=Path(__file__).resolve().parents[1];o=r/'out/t73/pc-current';o.mkdir(parents=True,exist_ok=True)
b=Path('/home/icasula/e1-t427-pc-bank');inc=o/'include'
if not inc.exists():shutil.copytree(b/'pc-include',inc)
shutil.copytree(r/'out/t73/library/tree',inc,dirs_exist_ok=True,symlinks=True,ignore=shutil.ignore_patterns('src'))
for rel in ['include','diagnostics','nro32/include','nro32/src']:
 shutil.copytree(r/'renderer/switch_videocore'/rel,inc,dirs_exist_ok=True)
if not (inc/'src').exists():(inc/'src').symlink_to('.')
for h in (r/'runtime/switch/source').glob('*.h'):shutil.copy2(h,inc/h.name)
jobs=[];mapping={}
for name,cmd,cwd in json.loads((b/'uniform-jobs.json').read_text()):
 relative=name.split('/src/',1)[-1].removesuffix('.o')
 if not relative.startswith(('shader_recompiler/','video_core/')):continue
 source=inc/relative
 if not source.exists():source=Path(cmd[cmd.index('-c')+1])
 cmd=list(cmd);cmd[1:1]=['-I'+str(inc),'-I'+str(r/'renderer/switch_videocore/abi')]
 cmd[cmd.index('-c')+1]=str(source);dest=o/(relative.replace('/','__')+'.o');cmd[cmd.index('-o')+1]=str(dest)
 cmd[1:1]=['-DVK_ENABLE_BETA_EXTENSIONS=']
 if relative=='video_core/buffer_cache/buffer.cpp':cmd[1:1]=['-include',str(inc/'t196_buffer_diag.h')]
 cmd[1:1]=['-MD','-MF',str(dest.with_suffix('.d'))]
 jobs.append((relative,cmd,cwd));mapping[Path(name).name]=str(dest)
# Include TUs absent from the old dependency subset as well, so the current compiler is uniform.
have={name for name,_,_ in jobs}
template=list(next(cmd for name,cmd,_ in jobs if name=='shader_recompiler/recompiler.cpp'));cwd=jobs[0][2]
for folder in ['shader_recompiler','video_core']:
 for source in sorted((inc/folder).rglob('*.cpp')):
  relative=str(source.relative_to(inc))
  if relative in have:continue
  cmd=list(template);dest=o/(relative.replace('/','__')+'.o');cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(dest);cmd[cmd.index('-MF')+1]=str(dest.with_suffix('.d'))
  jobs.append((relative,cmd,cwd));mapping[source.name+'.o']=str(dest)
# Preserve real PM4 runner, append actual source-derived build identity for scoped caches.
import hashlib
identity=hashlib.sha256(Path(__file__).read_bytes()+b'T73-diagnostic-PC-current-tree\0'+b''.join(p.read_bytes() for p in sorted(inc.rglob('*')) if p.is_file())).hexdigest()
main='#include <chrono>\n#include "lift_session.h"\n#include "t196_buffer_diag.h"\n'+Path('/home/icasula/e3-t588-pc/main.cpp').read_text()
main=main.replace(' try{',' try{\n  check(lift_session_reserve(".","'+identity[:32]+'",std::chrono::steady_clock::now().time_since_epoch().count(),getpid())==1,"session reserve");\n  t196_init();',1)
main=main.replace('lift_vc_shutdown();','lift_vc_shutdown();lift_session_end();')
(o/'main.cpp').write_text(main)
base=json.loads(Path('/home/icasula/e3-t588-pc/commands.json').read_text())
_,cmd,cwd=next(x for x in base if x[0]=='main');cmd=list(cmd);cmd[1:1]=['-I'+str(inc)];cmd[cmd.index('-c')+1]=str(o/'main.cpp');cmd[cmd.index('-o')+1]=str(o/'main.o');jobs.append(('main',cmd,cwd))
(o/'diagnostics.cpp').write_text('#include <vk_mem_alloc.h>\n#include "'+str(r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp')+'"\n')
diag=list(template);diag[1:1]=['-ffunction-sections','-fdata-sections'];diag[diag.index('-c')+1]=str(o/'diagnostics.cpp');diag[diag.index('-o')+1]=str(o/'diagnostics.o');diag[diag.index('-MF')+1]=str(o/'diagnostics.d');jobs.append(('diagnostics',diag,cwd))
session=['/usr/bin/clang-19','-O2','-ffunction-sections','-fdata-sections','-I'+str(r/'runtime/switch/source'),'-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(o/'session.o')];jobs.append(('session',session,cwd))
for name,source in [('backend',r/'renderer/switch_videocore/abi/backend.cpp'),('readback',Path('/home/icasula/e1-t412-nro41-drain-t401/tests/t8b_native/readback.cpp'))]:
 cmd=list(template);cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(o/(name+'.o'));cmd[cmd.index('-MF')+1]=str(o/(name+'.d'));cmd[1:1]=['-I'+str(r/'renderer/switch_videocore/abi')];
 if name=='backend':cmd.insert(1,'-DT8B_NATIVE_DIAGNOSTICS=1')
 jobs.append((name,cmd,cwd));mapping[name+'.o']=str(o/(name+'.o'))
cmd=list(template);cmd[1:1]=['-ffunction-sections','-fdata-sections'];cmd[cmd.index('-c')+1]=str(r/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp');cmd[cmd.index('-o')+1]=str(o/'diag_switches.o');cmd[cmd.index('-MF')+1]=str(o/'diag_switches.d');jobs.append(('diag_switches',cmd,cwd))
def go(job):
 name,cmd,cwd=job;dest=Path(cmd[cmd.index('-o')+1])
 if dest.exists() and name not in ['main','session','diagnostics','backend','readback']:return
 with dest.with_suffix('.log').open('w') as f:p=subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f)
 print(name,p.returncode,flush=True);assert p.returncode==0,name
(o/'commands.json').write_text(json.dumps(jobs,indent=2))
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(go,jobs))
link=[x for x in json.loads((b/'link-uniform.json').read_text()) if x!='-rdynamic']
mapping.update({key.removesuffix('.cpp.o')+'.o':value for key,value in list(mapping.items()) if key.endswith('.cpp.o')})
mapping.update({key.removeprefix('vk_'):value for key,value in list(mapping.items()) if key.startswith('vk_')})
mapping['buffer.o']=mapping['buffer_cache.cpp.o']
mapping.update({'texture.o':mapping['texture_cache.cpp.o'],'presenter.o':mapping['vk_presenter.cpp.o'],'shader_hle.o':mapping['vk_shader_hle.cpp.o']})
link=[mapping.get(Path(x).name,x) if x.endswith('.o') else x for x in link]
link=[str(o/'main.o') if Path(x).name=='bink_main.o' else x for x in link];link[link.index('-o')+1]=str(o/'replay')
link[1:1]=['-Wl,--gc-sections',str(o/'diagnostics.o'),str(o/'session.o'),str(o/'diag_switches.o')]
with (o/'link.log').open('w') as f:subprocess.run(link,cwd=jobs[0][2],stdout=f,stderr=f,check=True)
(o/'link.json').write_text(json.dumps(link,indent=2))
