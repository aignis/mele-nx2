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
identity=hashlib.sha256(b''.join(p.read_bytes() for p in sorted(inc.rglob('*')) if p.is_file())).hexdigest()
main=Path('/home/icasula/e3-t588-pc/main.cpp').read_text()+ '\nextern "C" const char* lift_session_build(){return "t73-pc-'+identity+'";}\n'
(o/'main.cpp').write_text(main)
base=json.loads(Path('/home/icasula/e3-t588-pc/commands.json').read_text())
_,cmd,cwd=next(x for x in base if x[0]=='main');cmd=list(cmd);cmd[1:1]=['-I'+str(inc)];cmd[cmd.index('-c')+1]=str(o/'main.cpp');cmd[cmd.index('-o')+1]=str(o/'main.o');jobs.append(('main',cmd,cwd))
def go(job):
 name,cmd,cwd=job;dest=Path(cmd[cmd.index('-o')+1])
 if dest.exists():return
 with dest.with_suffix('.log').open('w') as f:p=subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f)
 print(name,p.returncode,flush=True);assert p.returncode==0,name
(o/'commands.json').write_text(json.dumps(jobs,indent=2))
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(go,jobs))
link=json.loads((b/'link-uniform.json').read_text())
link=[mapping.get(Path(x).name,x) if x.endswith('.o') else x for x in link]
link=[str(o/'main.o') if Path(x).name=='bink_main.o' else x for x in link];link[link.index('-o')+1]=str(o/'replay')
with (o/'link.log').open('w') as f:subprocess.run(link,cwd=jobs[0][2],stdout=f,stderr=f,check=True)
(o/'link.json').write_text(json.dumps(link,indent=2))
