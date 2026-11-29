"""Build the existing coherent producer from the sealed destination89 effective tree.
Artifacts stay outside git. No profile is invented, imported from83, or GPU initialized.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys,os
from capture_input import destination,require,sha
R=Path(__file__).resolve().parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--target-delivery',type=Path,required=True);p.add_argument('--effective',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 require(shutil.disk_usage('/mnt/c').free>=20*1024**3,'C: below20GiB')
 target=destination(a.target_delivery);delivery=json.loads(a.target_delivery.read_text());root=a.target_delivery.parent
 require(sha(a.effective/'t8_cache_identity.h')==sha(root/'89-cache-identity.h'),'effective cache identity mismatch')
 receipt=json.loads((root/'89-library-receipt.json').read_text())
 require(sha(a.effective.parent/'libshadps4_videocore_sw2.a')==receipt['library_sha256'],'effective library receipt mismatch')
 # Verify source dependencies saved at compilation of the destination library.
 verified={}
 for f in a.effective.parent.glob('*.compiled-deps.json'):
  for name,h in json.loads(f.read_text()).items():
   require(sha(name)==h,'destination dependency changed: '+name);verified[name]=h
 require(len(verified)>1000,'missing destination compilation dependencies')
 a.out.mkdir(parents=True,exist_ok=False);tree=a.out/'effective';shutil.copytree(a.effective,tree,symlinks=True)
 manifest={str(f.relative_to(tree)):sha(f) for f in sorted(tree.rglob('*')) if f.is_file()}
 (a.out/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 info=dict(build=target['build'],cache_identity=target['cache'],delivery_sha256=target['delivery_sha256'],serializer_version=478,
  serializer_sha256=sha(tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp'),profile_layout_sha256=sha(tree/'shader_recompiler/profile.h'),
  profile_bytes=60,source_manifest_sha256=sha(a.out/'source-manifest.json'))
 (tree/'compiler_destination.h').write_text('#pragma once\n#define T985_BUILD '+json.dumps(target['build'])+'\n#define T985_COMPILER_INFO R"binding('+json.dumps(info,sort_keys=True)+')binding"\n')
 for script,args in [('build_native.py',[tree,a.out/'native']),('build_producer.py',[tree,a.out/'native',a.out/'driver',R/'tests/t985/produce_stage.cpp'])]:
  subprocess.run([sys.executable,str(R/'tests/t985'/script),*map(str,args)],check=True)
 driver=a.out/'driver/producer';actual=json.loads(subprocess.check_output([str(driver),'--compiler-info'],text=True,env=dict(os.environ,XDG_DATA_HOME=str(a.out))));require(actual==info,'embedded compiler binding mismatch')
 # Preserve every actual native dependency, including host libraries/support, for audit.
 dependencies={}
 for f in [*(a.out/'native').glob('*.d'),*(a.out/'driver').glob('*.d')]:
  for name in f.read_text().replace(chr(92)+chr(10),' ').split()[1:]:
   path=Path(name);path=path if path.is_absolute() else Path('/home/icasula/e3-t5-f952-20261123/build')/path
   dependencies[str(path.resolve())]=sha(path)
 (a.out/'native-dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
 build=json.loads((a.out/'driver/build.json').read_text());objects={str(Path(x).resolve()):sha(x) for x in build['link'] if x.endswith(('.o','.a')) and Path(x).is_file()}
 binding=info|dict(delivery_path=str(a.target_delivery.resolve()),producer_sha256=sha(driver),destination_commit=delivery['commit'],destination_library_sha256=receipt['library_sha256'],destination_dependencies_verified=len(verified),
  native_dependencies_sha256=sha(a.out/'native-dependencies.json'),link_inputs=objects,missing_physical_capture='sdmc:/me1/runs/'+target['build']+'/<run>/shader-input-N/{inputs,meta478,hashes,complete}',profile_source='raw profile blob in the same closed inputs; no standalone83 profile accepted',profile_status='awaiting real closed destination89 capture; never use83 profile',scope='compiled driver only; no real variant, package or GPU fallback validation')
 (a.out/'compiler-binding.json').write_text(json.dumps(binding,indent=2)+'\n')
 require(all(sha(tree/n)==h for n,h in manifest.items()),'effective source changed during build')
 print('PASS destination89 driver',driver,'profile pending',flush=True)
if __name__=='__main__':main()
