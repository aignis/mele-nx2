"""Complete compute-only destination89 package from validated T1090 outputs."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
p=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);o=a.parse_args().out;o.mkdir(parents=True,exist_ok=False)
g=o/'generation';g.mkdir();env=dict(os.environ,XDG_DATA_HOME=str(o/'userdata'));(o/'userdata').mkdir()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def run(args,log):
 r=subprocess.run(list(map(str,args)),env=env,text=True,capture_output=True);log.write_text(r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(str(log))
 return r.stdout
baseline=json.loads((p/'out/t1084/delivery.json').read_text());binding=p/'out/t1090-final/compiler-binding.json'
b=json.loads(binding.read_text());assert b['build']==baseline['build'] and b['cache_identity']==baseline['identity'] and b['serializer_version']==478
sourceproof=json.loads((p/'out/t1084/result.json').read_text())['sources']
assert all(sha(Path(path))==h for path,h in sourceproof.items())
originals=json.loads((p/'out/t1078/originals.json').read_text());captures=Path('/home/icasula/e4-ftp-nro89-20261129-690311ac-5d4bb71e')
assert originals=={str(f.relative_to(captures)):sha(f) for f in captures.rglob('*') if f.is_file()}
# Rebuild the existing writer/consumer against the effective 89 source, unchanged.
run([sys.executable,p/'tests/t1084/build_compute.py','--out',o/'tool'],o/'build.log')
tool=o/'tool/tool';decoder=p/'out/t1078/decoder-final/decode'
rows=json.loads((p/'out/t1090-final/result.json').read_text())['translations'];included=[];excluded=[];duplicates=[];owners={}
def merge(f,owner):
 target=g/f.name
 if target.exists():
  if target.read_bytes()!=f.read_bytes():raise RuntimeError('conflicting native filename '+f.name)
  duplicates.append(dict(file=f.name,first=owners[f.name],duplicate=owner))
 else:target.write_bytes(f.read_bytes());owners[f.name]=owner
for row in rows:
 name=row['capture'];src=p/'out/t1090-final'/name/'generation';meta=next(src.glob('*.meta'))
 assert row['returncode']==row['audit_returncode']==row['spirv_val_returncode']==0
 assert row['files']=={f.name:sha(f) for f in src.iterdir()}
 state=json.loads((p/'out/t1090-final'/name/'audit/meta-decode.log').read_text().splitlines()[0])
 if state['stage']!=6 or state['logical_stage']!=5:excluded.append(dict(capture=name,stage=state['stage']));continue
 receipt=p/'out/t1078'/name/'prepared/capture.json';c=json.loads(receipt.read_text())
 assert c['build']==baseline['build'] and c['cache_identity']==baseline['identity']
 assert c['profile_sha256']=='59ccd534a7fef64ddeb9eab736cc65a782be94ba3ae5b7d945b5095f1d805ae1'
 for f in src.iterdir():merge(f,name)
 keypath=g/('c_'+meta.stem+'.key'); prior=keypath.read_bytes() if keypath.exists() else None
 run([tool,'generate',g,meta.name],o/(name+'-writer.log'))
 if prior is not None:
  assert prior==keypath.read_bytes(), 'conflicting compute key'
  duplicates.append(dict(file=keypath.name,duplicate=name))
 raw=o/(name+'.meta.raw');raw.write_bytes(meta.read_bytes()[88:]);decoded=json.loads(run([decoder,'meta',raw],o/(name+'-meta-roundtrip.log')).splitlines()[0]);assert decoded==state
 key=g/('c_'+meta.stem+'.key');assert key.exists()
 rawkey=o/(name+'.key.raw');rawkey.write_bytes(key.read_bytes()[88:]);keyinfo=json.loads(run([decoder,'key',rawkey],o/(name+'-key-roundtrip.log')).splitlines()[0]);assert keyinfo==dict(compute=1,references=[state['permutation_hash']])
 assert (g/f"0x{state['program_hash']:016x}_{state['permutation_index']}.spv").exists()
 included.append(dict(capture=name,metadata=meta.name,key=key.name,state=state,prepared_receipt_sha256=sha(receipt),validated_spirv=row['files'],strict_roundtrip=True))
assert len(rows)==109 and included
run([sys.executable,p/'scripts/t235_make_package.py',g,o/'package'],o/'packager.log')
for row in included:run([tool,'read',o/'package',row['metadata']],o/(row['capture']+'-consumer.log'))
manifest=dict(destination_build=baseline['build'],identity=baseline['identity'],producer_commit='bb324005dfe29a6288a05face000b58b3e86704c',writer_commit='953e9bf74eab71c9cbe0ce5e414ecbb2ed261481',compiler_binding_sha256=sha(binding),effective_source_hashes=sourceproof,consumer_build_sha256=sha(o/'tool/build.json'),decoder_sha256=sha(decoder),captures_total=len(rows),compute=included,excluded_graphics=excluded,duplicates=duplicates,conflicts=[],files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in (o/'package').iterdir()},SPIRV_validation='reused T1090 Vulkan1.3 PASS, byte hashes verified',package_read=True,strict_roundtrip=True,unknown_selection_fallback=True,GPU_validated=False,FTP=False)
(o/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PASS',len(included),'compute captures;',len(excluded),'graphics excluded;',len(duplicates),'identical file duplicates;',len(list(g.glob('*.key'))),'keys')
