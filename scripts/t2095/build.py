"""Run actual-parser differential bank and targeted effective Switch consumer builds."""
import pathlib,json,subprocess,sys,hashlib,shutil,time
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2095-fetch-parser');R=O/'source';W=pathlib.Path('/tmp/me1-build/t2095');(W/'objects').mkdir(parents=True,exist_ok=True)
r=json.loads((O/'recipe.json').read_text());cmd=r['units'][0]['command'];flags=cmd[1:cmd.index('-MD')]
host=[x for x in flags if not x.startswith(('-mcpu=','-mtp=','-fPIE','-mno-outline-atomics','-I/opt/devkitpro'))]
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
commands=[]
def run(c,name):
 if not name.startswith('dependencies-'):
  commands.append(c);(O/'bank-commands.json').write_text(json.dumps(commands,indent=2))
 p=subprocess.run(c,cwd=W,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(O/(name+'.log')).write_text(p.stdout);assert p.returncode==0,(name,p.stdout[-2500:]);return p.stdout
for root in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(root).free>40*1024**3
if '--objects-only' not in sys.argv:
 sources=[R/'scripts/t2095/bank.cpp',R/'baseline.cpp',R/'renderer/base133/base/shader_recompiler/frontend/fetch_shader.cpp',R/'fetch_serialization.cpp',R/'renderer/base133/base/shader_recompiler/frontend/decode.cpp',R/'renderer/base133/base/shader_recompiler/frontend/format.cpp',R/'renderer/switch_videocore/tests/fetch_shader_host_support.cpp']
 # Keep old decoder reference uninstrumented: its known unaligned readu64 is not this change.
 objs=[]
 for i,src in enumerate(sources):
  obj=W/('bank-'+str(i)+'.o');
  if not ('--resume-bank' in sys.argv and i>0 and obj.exists()): run(['g++',*host,'-O1','-ffunction-sections','-fdata-sections','-c',str(src),'-o',str(obj),'-UNDEBUG'],'bank-compile-'+str(i))
  objs.append(str(obj))
 up=pathlib.Path('/home/icasula/e3-t5-f952-20261123/upstream');spd=[str(p) for p in (up/'externals/spdlog/src').rglob('*.cpp') if p.name not in ['os_windows.cpp','wincolor_sink.cpp']]
 run(['g++',*host,*objs,*spd,'-pthread','-Wl,--gc-sections','-o',str(W/'bank')],'bank-link');result=run([str(W/'bank')],'bank-run');print(result,flush=True)
 (O/'bank.json').write_text(json.dumps(dict(task='T2095',source_commit=r['source_commit'],status='PASS_DIFFERENTIAL_AND_SERIALIZATION',output=result,generated_baseline_sha256=sha(R/'baseline.cpp'),extracted_serialization_sha256=sha(R/'fetch_serialization.cpp')),indent=2))
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rows=[]
def compile_unit(u):
 existing=O/(u['unit']+'.receipt.json')
 target=O/u['unit']
 if '--reuse-objects' in sys.argv and existing.exists() and target.exists():
  previous=json.loads(existing.read_text())
  assert all(x['commit']==r['source_commit'] for x in previous['sources'])
  assert previous['object']['sha256']==sha(target) and previous['compile_returncode']==0
  return dict(member=u['unit'],sha256=sha(target),receipt=str(existing),receipt_sha256=sha(existing),reused=True)
 c=u['command'];src=pathlib.Path(c[c.index('-c')+1]);obj=pathlib.Path(c[c.index('-o')+1]);dep=pathlib.Path(c[c.index('-MF')+1]);probe=c.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(W/(u['unit']+'.dependencies.txt'));run(probe,'dependencies-'+u['unit'])
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p) for p in deps if pathlib.Path(p).is_file()};headers=[(pathlib.Path(p).relative_to(R).as_posix().replace('header-overlay/','renderer/base133/base/'),p) for p in before if pathlib.Path(p).is_relative_to(R) and p!=str(src)]
 rec=O/(u['unit']+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=c,source_repo=r['source_repo'],source_commit=r['source_commit'],sources=[(src.relative_to(R).as_posix(),str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R));(O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-2200:]);assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers']);target=O/u['unit'];shutil.copy2(obj,target);print('PASS compiled',u['unit'],flush=True)
 return dict(member=u['unit'],sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec))
from concurrent.futures import ThreadPoolExecutor
selected=r['units']
if '--supplemental' in sys.argv:
 initial={'src__shader_recompiler__frontend__fetch_shader.cpp.o','src__video_core__renderer_vulkan__vk_graphics_pipeline.cpp.o','src__video_core__renderer_vulkan__vk_pipeline_serialization.cpp.o','src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o'}
 selected=[u for u in selected if u['unit'] not in initial]
with ThreadPoolExecutor(max_workers=2) as pool: rows=list(pool.map(compile_unit,selected))
(O/('objects-supplemental.json' if '--supplemental' in sys.argv else 'objects.json')).write_text(json.dumps(dict(source_commit=r['source_commit'],objects=rows,status='PASS_TARGETED_CONSUMERS'),indent=2))
