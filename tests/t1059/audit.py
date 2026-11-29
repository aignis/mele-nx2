from pathlib import Path
import json,hashlib,subprocess,tempfile,sys,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t1059';T=O/'tree';B=Path('/home/icasula/e1-t1024-instrumentation/out/t1024');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt=json.loads((O/'receipt.json').read_text());assert receipt['base']=='5f8dedd2'
sealed=Path('/mnt/v/masseffect/me1-sw2/out/t1030/7e81a204');delivery=json.loads((sealed/'delivery.json').read_text());assert sha(sealed/'source-tree.json')==delivery['source_manifest_sha256']
for rel,record in json.loads((sealed/'source-tree.json').read_text()).items():assert sha(B/'tree'/rel)==record['sha256'],rel
assert sha(O/'libshadps4_videocore_sw2.a')==receipt['library_sha256']
assert (T/'t1059_shader_capture.h').read_bytes()==(R/'renderer/switch_videocore/include/t1059_shader_capture.h').read_bytes()
assert (T/'shader_recompiler/ir/passes/srt_runtime.h').read_bytes()==(R/'scripts/t8_srt_runtime.h').read_bytes()
# Reproduce hooks from the exact sealed87 source tree, without modifying it.
sys.path.insert(0,str(R/'scripts'));from t1059_capture_overlay import generate
with tempfile.TemporaryDirectory(dir=O) as tmp:
 t=Path(tmp)
 for rel in ['shader_recompiler/frontend/decode.h','shader_recompiler/frontend/fetch_shader.cpp','video_core/renderer_vulkan/vk_pipeline_cache.cpp']:
  f=t/rel;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(B/'tree'/rel,f)
 generate(t,R)
 for f in t.rglob('*'):
  if f.is_file():assert sha(f)==sha(T/f.relative_to(t)),str(f)
deps={};objects={}
for name in receipt['rebuilt']:
 compiled=json.loads((O/(name+'.compiled-deps.json')).read_text())
 for path,h in compiled.items():assert sha(path)==h,path
 f=O/(name+'.d');paths=f.read_text().replace(chr(92)+chr(10),' ').split()[1:]
 for path in paths:
  d=Path(path);assert d.exists(),path
  assert '/tree/' not in path or d.is_relative_to(T),path
  assert (O/name).stat().st_mtime>=d.stat().st_mtime,path
  deps[path]=sha(d)
 objects[name]=sha(O/name)
source_manifest={str(f.relative_to(T)):sha(f) for f in T.rglob('*') if f.is_file()}
source_delta=[k for k,v in source_manifest.items() if not (B/'tree'/k).exists() or sha(B/'tree'/k)!=v]
assert sorted(source_delta)==sorted(receipt['delta'])
base=Path('/mnt/v/masseffect/me1-sw2/out/t1030/7e81a204/libshadps4_videocore_sw2.a');assert sha(base)==receipt['base_library_sha256']
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
with tempfile.TemporaryDirectory(dir=O) as tmp:
 t=Path(tmp);a=t/'base';b=t/'new';a.mkdir();b.mkdir()
 subprocess.run([ar,'x',str(base)],cwd=a,check=True);subprocess.run([ar,'x',str(O/'libshadps4_videocore_sw2.a')],cwd=b,check=True)
 assert sorted(f.name for f in a.iterdir())==sorted(f.name for f in b.iterdir())
 for f in b.iterdir():
  assert sha(f)==receipt['members'][f.name]
  assert sha(f)==(objects[f.name] if f.name in objects else sha(a/f.name))
assert 'ShaderMetaVersion = 478u' in (T/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text()
assert '-DT1059_TEST_IO' not in str([json.loads((O/(n+'.json')).read_text()) for n in receipt['rebuilt']])
result=dict(status='PASS',base='5f8dedd2',library=sha(O/'libshadps4_videocore_sw2.a'),objects=objects,dependencies=deps,source_manifest=source_manifest,free=shutil.disk_usage('/mnt/c').free,limitations='Synthetic capture/SRT closure on Thor and QEMU; full translation, guest/Vulkan and physical Switch not tested. No coverage promise for unobserved shaders.')
(O/'audit.json').write_text(json.dumps(result,indent=2));print('PASS audit',len(objects),'objects',len(deps),'dependencies',flush=True)
