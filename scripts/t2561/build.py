"""Recompose native Linux closure using existing T2144/T2158 recipes and F4 headers."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess,time,tarfile
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'.relevo/worktrees/t2521-capture';B=Path('/tmp/me1-build/t2561');O=R/'out/t2561';U=Path('/home/icasula/e3-t5-f952-20261123');S=B/'source';T=B/'unified/src';start=time.monotonic()
prior=json.loads((O/'build.json').read_text()) if (O/'build.json').exists() else {}
for row in prior.get('commands',[]):
 dep=Path(row['command'][row['command'].index('-MF')+1])
 if row.get('rc')==0 and dep.exists():
  paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
  row['dependencies']=[dict(path=n,sha256=hashlib.sha256(Path(n).read_bytes()).hexdigest()) for n in dict.fromkeys(paths) if Path(n).is_file()]
B.mkdir(parents=True,exist_ok=True);S.mkdir(exist_ok=True);O.mkdir(exist_ok=True)
def git(*args):return subprocess.check_output(['git','--git-dir='+str(R/'.git/worktrees/t2521-capture'),'--work-tree='+str(W),*args])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
commit=git('rev-parse','HEAD').decode().strip();archive=B/'source.tar';archive.write_bytes(git('archive',commit,'renderer','runtime','tests/t8b_native'))
with tarfile.open(archive) as f:f.extractall(S,filter='data')
shutil.copytree(U/'upstream/src',T,dirs_exist_ok=True);shutil.copytree(S/'renderer/base133/base',T,dirs_exist_ok=True)
for n in ['core/memory.h','core/debug_state.h','core/emulator_settings.h']:shutil.copyfile(U/'upstream/src'/n,T/n)
# Exact existing T2106 method; production layout and identity mappings retained.
s=(T/'core/memory.h').read_text();needle='public:\n    explicit MemoryManager();';assert needle in s
method='''public:\n    static constexpr VAddr ManagedMinimum = 0x400000;\n    bool IsMappedRange(VAddr a, u64 n) {\n        if (!n || a < ManagedMinimum || n > UINT64_MAX-a) return false;\n        std::shared_lock lk{mutex};\n        const auto end=a+n;\n        while(a<end) {\n            auto it=vma_map.upper_bound(a);\n            if(it==vma_map.begin()) return false;\n            --it;\n            const auto& v=it->second;\n            if(!v.IsMapped() || a<v.base || a-v.base>=v.size) return false;\n            const auto available=v.size-(a-v.base);\n            a+=std::min<u64>(available,end-a);\n        }\n        return true;\n    }\n    explicit MemoryManager();'''
(T/'core/memory.h').write_text('#include <shared_mutex>\n'+s.replace(needle,method))
for layer in ['01','10']:
 for p in (S/f'renderer/base133/layers/{layer}').rglob('*.h'):
  dest=T/p.relative_to(S/f'renderer/base133/layers/{layer}')
  if (layer=='01' and not (S/'renderer/base133/base'/p.relative_to(S/f'renderer/base133/layers/{layer}')).exists()) or (layer=='10' and not dest.exists()):dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
shim=B/'linux_commands.h';shim.write_text('#pragma once\n#include "video_core/renderer_vulkan/vk_common.h"\n#include "commands116.h"\nstatic_assert(sizeof(Blackbox116::Command)==sizeof(vk::CommandBuffer));\n')
old=json.loads((R/'out/t2144-linux-command/result.json').read_text());aux=json.loads((R/'out/t2158-native-aux/receipt.json').read_text());jobs=[]
def rewrite(x):
 return x.replace('/tmp/me1-build/t2140',str(B)).replace('/tmp/me1-build/t2136',str(B)).replace('/tmp/me1-build/t2144',str(B)).replace('/tmp/me1-build/t2158',str(B/'aux')).replace('/mnt/v/masseffect/me1-sw2/out/wt-e2-fixed',str(S))
for row in old['commands']:
 relative=row['object'].split('CMakeFiles/shadps4.dir/src/',1)[1][:-2];candidates=[S/'renderer/base133/layers/01'/Path(relative).name,S/'renderer/base133/base'/relative,U/'upstream/src'/relative]
 if relative in ['video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_master_semaphore.cpp']:candidates.insert(0,S/'renderer/base133/layers/10'/Path(relative).name)
 source=next(p for p in candidates if p.exists());dest=T/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
 cmd=[rewrite(x) for x in row['command']];jobs.append(dict(name=relative,command=cmd,source=str(dest),source_origin=str(source),old_object=row['output']['path']))
for row in aux['recipe']:
 name=row['name'];source=R/'out/t2158-native-aux/sources'/Path(row['source_frozen']['path']).name;dest=B/'aux/sources'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
 cmd=[rewrite(x) for x in row['command']];cmd[cmd.index('-MF')+1]=str(B/('aux-'+name+'.d'));jobs.append(dict(name='aux/'+name,source=str(dest),source_origin=str(source),command=cmd))
checkpoint=prior
reusable={r['name']:r for r in checkpoint.get('commands',[]) if r.get('rc')==0}
result=dict(task='T2561',commit=commit,status='BUILDING',transformations=['T2144 unified includes with F4 base/layers','T2106 existing IsMappedRange method','T2158 preserved auxiliary source bytes'],commands=[],limits=['Not yet linked or executed; historical fixture provenance retained.'])
def save(): (O/'build.json').write_text(json.dumps(result,indent=2)+'\n')
save()
for job in jobs:
 if time.monotonic()-start>44*60:result.update(status='BUDGET_TIME_STOP');break
 size=sum(p.stat().st_size for p in B.rglob('*') if p.is_file())
 if size>4*1024**3:result.update(status='BUDGET_DISK_STOP',temporary_bytes=size);break
 previous=reusable.get(job['name'])
 if previous and previous.get('dependencies') and all(Path(d['path']).is_file() and sha(Path(d['path']))==d['sha256'] for d in previous['dependencies']) and previous['command']==job['command'] and sha(Path(job['source']))==previous['source_sha256'] and Path(previous['output']['path']).is_file() and sha(Path(previous['output']['path']))==previous['output']['sha256']:
  result['commands'].append(previous);continue
 cmd=job['command'];obj=Path(cmd[cmd.index('-o')+1]);obj.parent.mkdir(parents=True,exist_ok=True);before=sha(Path(job['source']));p=subprocess.run(cmd,cwd=U/'build',capture_output=True,text=True,timeout=300)
 (O/(job['name'].replace('/','_')+'.log')).write_text(p.stdout+p.stderr);job.update(rc=p.returncode,source_sha256=before,source_stable=before==sha(Path(job['source'])))
 if p.returncode==0:job['output']=dict(path=str(obj),sha256=sha(obj))
 else:job['error']=p.stderr[-6000:]
 result['commands'].append(job);result['elapsed_seconds']=time.monotonic()-start;save();print(job['name'],p.returncode,flush=True)
 if p.returncode:result.update(status='BLOCKED_COMPILE',first_blocker=job['name']);break
else:result['status']='CLOSURE_COMPILED_NOT_LINKED'
save();print(result['status'],flush=True)
