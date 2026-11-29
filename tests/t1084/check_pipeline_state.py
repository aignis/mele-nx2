"""Read-only proof of missing pipeline state for destination89; no fabricated keys."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys
p=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(p/'tests/t1059'))
from validate import Reader
spec=importlib.util.spec_from_file_location('packager',p/'scripts/t235_make_package.py');packager=importlib.util.module_from_spec(spec);spec.loader.exec_module(packager)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);args=a.parse_args();args.out.mkdir(exist_ok=False,parents=True)
root=Path('/home/icasula/e2-t1062-nro89/out/t1059/tree');captures=Path('/home/icasula/e4-ftp-nro89-20261129-690311ac-5d4bb71e')
old=json.loads((p/'out/t1078/originals.json').read_text());assert old=={str(f.relative_to(captures)):sha(f) for f in captures.rglob('*') if f.is_file()}
rows=[]
for folder in sorted(captures.glob('shader-input-*'),key=lambda f:int(f.name.rsplit('-',1)[1])):
 r=Reader((folder/'inputs').read_bytes());assert r.num('I')==1
 build,run,identity=r.blob(),r.blob(),r.blob();ph,idx,base=r.num(),r.num(),r.num();code,ud,profile=r.blob(),r.blob(),r.blob();count=r.num()
 for _ in range(count):r.num();r.num('I');r.num('?');r.blob()
 assert r.i==len(r.b) or (r.i+1==len(r.b) and r.b[-1]==0)
 rows.append(dict(capture=folder.name,build=build.decode(),run=run.decode(),identity=identity.decode(),permutation_hash=f'{ph:016x}',permutation_index=idx,code_bytes=len(code),ud_bytes=len(ud),profile_sha256=hashlib.sha256(profile).hexdigest(),read_records=count,tail_bytes=len(r.b)-r.i,files=sorted(f.name for f in folder.iterdir())))
assert len(rows)==109 and all(x['files']==['complete','hashes','inputs','meta478'] for x in rows)
previous=json.loads((p/'out/t1078/result.json').read_text());assert len(previous['conforming'])==75
preserved={}
for name in previous['conforming']:
 g=Path(json.loads((p/'out/t1078'/name/'validation.json').read_text())['generation'])
 audit=json.loads((p/'out/t1078'/name/'audit/result.json').read_text());assert all(sha(g/f)==h for f,h in audit['files'].items());preserved[name]=dict(path=str(g),files=audit['files'])
try:packager.inspect_generation(p/'out/t1078/conforming-generation')
except ValueError as e:assert str(e)=='no reloadable native variants/pipeline keys';blocker=str(e)
else:raise AssertionError('unexpected reloadable generation')
files=['src/video_core/renderer_vulkan/vk_pipeline_cache.cpp','src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp','src/video_core/renderer_vulkan/vk_graphics_pipeline.h','src/video_core/renderer_vulkan/vk_graphics_pipeline.cpp','src/video_core/cache_storage.cpp','t1059_shader_capture.h','t235_shader_package.h','t8_cache_identity.h','t8_cache_io.h']
result=dict(task='T1084 (variantes importables)',status='graphics_missing_state_compute_separate',destination_changed=False,captures_unchanged=True,conforming_translations_preserved=75,blocker=blocker,keys_found=list(map(str,captures.rglob('*.key'))),schema_fields=['version','build','run','cache_identity','permutation_hash','permutation_index','pgm_base','code','userdata','profile','read_records'],scope='stage-only prior generation; compute key derivation checked separately in compute_variant.cpp',missing=['complete GraphicsPipelineKey including all stage_hashes and fixed function state','GraphicsPipeline::SerializationSupport as populated on destination GPU','association of pipeline stage_hashes with closed stage captures and complete metadata/SPIR-V closure'],producer_hook=dict(file=str(root/files[1]),function='RegisterPipelineData(GraphicsPipelineKey, hash, SerializationSupport)',line=47,reason='exact existing writer478 after GraphicsPipeline construction; occurs after per-stage capture Context ends'),sources={str(root/f):sha(root/f) for f in files},captures=rows,preserved=preserved)
(args.out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS: 109 originals unchanged; 75 translations preserved; exact missing pipeline state reproduced')
