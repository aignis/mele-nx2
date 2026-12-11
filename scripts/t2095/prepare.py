"""Freeze committed T2095 inputs and effective F2 compiler recipes."""
import io,json,pathlib,subprocess,tarfile,shutil,sys
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2095-fetch-parser');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse',sys.argv[1] if len(sys.argv)>1 else 'HEAD'],text=True).strip(); base='76d7206e063db2ff92281e498fdbdd98695cc086'
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','renderer/switch_videocore/tests/fetch_shader_host_support.cpp','scripts/t2095','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(O/'source',filter='data')
R=O/'source'
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 dst=R/'header-overlay'/gp;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,dst)
old='/mnt/v/masseffect/me1-sw2/out/t2068-f2/source';new='/mnt/v/masseffect/me1-sw2/out/t2095-fetch-parser/source'
cmd=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t2068-f2/recipe.json').read_text())['units'][0]['command']; cmd=[x.replace(old,new).replace('/tmp/me1-build/t2068','/tmp/me1-build/t2095') for x in cmd]
plan=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text())
scan="from pathlib import Path; import json; p=Path('/tmp/me1-build/t1958/final-renderer'); print(json.dumps([x.name[:-2] for x in p.glob('*.d') if 'shader_recompiler/frontend/fetch_shader.h' in x.read_text()]))"
consumers=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',scan],text=True)); assert len(consumers)==13,consumers
combined=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t2068-f2/recipe.json').read_text())
f2={u['unit']:u['command'] for u in combined['units']}
units=[]
for u in plan['units']:
 if u['group']!='renderer' or u['unit'] not in consumers: continue
 if u['unit'] in f2:
  c=[x.replace(old,new).replace('/tmp/me1-build/t2068','/tmp/me1-build/t2095') for x in f2[u['unit']]]
 else:
  c=[x.replace('/tmp/me1-build/t1958/final-src',new).replace('/tmp/me1-build/t1958/final-renderer','/tmp/me1-build/t2095/objects') for x in u['command']]
  # Retain per-TU flags while giving integrated F2 headers precedence.
  c[1:1]=[x for x in cmd if x.startswith('-I'+new)]
 units.append(dict(unit=u['unit'],command=c))
assert len(units)==13
baseline=subprocess.check_output(['git','show',base+':renderer/base133/base/shader_recompiler/frontend/fetch_shader.cpp']).decode();baseline=baseline.replace('ParseFetchShader(', 'BaselineFetch(').replace('GetFetchShaderCode(', 'BaselineCode(');(R/'baseline.cpp').write_text(baseline)
s=(R/'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();a=s.index('void Gcn::FetchShaderData::Serialize');b=s.index('\nvoid PersistentSrtInfo',a)
(R/'fetch_serialization.cpp').write_text('#include "common/serdes.h"\n#include "shader_recompiler/frontend/fetch_shader.h"\nnamespace Shader {\n'+s[a:b]+'\n}\n')
r=dict(compile_remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2095-fetch-parser'],text=True).strip(),task='T2095',source_commit=commit,base_commit=base,source_repo='/mnt/v/masseffect/me1-sw2',units=units,partial=True,nro=False,upstream='c6b24ec1c74647c89b562b78b1aa06f576204dbb',notes=['Preserves optional API, vector attribute layout and semantic order for existing consumers.','inst_offset remains u8, including upstream truncation of 12-bit offsets, explicitly covered by differential bank.','No SharpFetch, Runtime, BackingPages, zlib, inlining or #5219.'])
(O/'recipe.json').write_text(json.dumps(r,indent=2));print(commit)
