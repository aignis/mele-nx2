"""Create auditable source snapshot: integration plus renderer F2 with two bindings files."""
from pathlib import Path
import subprocess,os,json,hashlib,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2271-bindings';B=Path('/tmp/me1-build/t2271');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
G=['git','-c','core.hooksPath=/dev/null','--git-dir='+str(R/'.git'),'--work-tree='+str(W)];head=subprocess.check_output(G+['rev-parse','e2/t2271-bindings'],text=True).strip();base='c9856893f1301d2aaed188e560e06a13599a8154'
paths=['renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h','renderer/base133/layers/01/vk_rasterizer.cpp']
env=os.environ.copy();env['GIT_INDEX_FILE']=str(B/'source-clean.index');assert not Path(env['GIT_INDEX_FILE']).exists()
def git(*args):return subprocess.check_output(G+list(args),env=env)
git('read-tree',head);git('restore','--source='+base,'--staged','--','renderer/base133');git('restore','--source=40022f94','--staged','--',*paths);tree=git('write-tree').decode().strip();commit=git('commit-tree',tree,'-p',head,'-m','T2271 compile snapshot: exact F2 renderer plus T2263 bindings only').decode().strip();git('update-ref','refs/heads/entrega/2271-f2-source',commit)
assert set(git('diff','--name-only',base,commit,'--','renderer').decode().splitlines())==set(paths)
assert subprocess.run(G+['cat-file','-e',commit+':renderer/base133/layers/01/t2217_trace.h'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode!=0
S=O/'source';assert not S.exists()
with tarfile.open(fileobj=io.BytesIO(git('archive',commit,'renderer/base133','scripts/t1987'))) as t:t.extractall(S,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=S/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(S/'renderer/base133/base'/gp,p)
read=lambda p:json.loads(Path(p).read_text());v=read(W/'metadata/t2263/verification.json');wanted=set(v['affected_members']);units=[]
for u in read(W/'metadata/tasks/T2181/recipe.json')['units']:
 if u['unit'] not in wanted:continue
 cmd=[s.replace('/mnt/v/masseffect/me1-sw2/out/t2181-f2',str(O)).replace('/tmp/me1-build/t2181',str(B)) for s in u['command']];cmd+=['-DT2217_TRACE=0'];units.append(dict(unit=u['unit'],command=cmd))
assert {u['unit'] for u in units}==wanted
(O/'recipe.json').write_text(json.dumps(dict(task='T2271',source_commit=commit,source_repo=str(R),integration_commit=head,baseline=base,bindings_source='40022f949794e4e6131515c2a53d56459b42b6c1',changed_paths=paths,units=units),indent=2)+'\n')
print('SOURCE_SNAPSHOT',commit,'four consumers; only two renderer paths changed')
