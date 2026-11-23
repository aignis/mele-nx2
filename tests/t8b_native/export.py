"""Export native run evidence, retaining failed attempts and accepted NRO checksum."""
from pathlib import Path
import json,shutil,hashlib,subprocess
root=Path.home()/'e3-t8b-native-20261123';p=Path(__file__).resolve().parents[2];out=Path('/mnt/v/masseffect/me1-sw2/out/e3-t8b-native-20261123');out.mkdir(exist_ok=True)
for file in root.glob('*.log'):shutil.copy2(file,out/file.name)
for file in root.glob('*.json'):shutil.copy2(file,out/file.name)
shutil.copy2(Path.home()/'e3-t5-f952-20261123/capture/manifest-ext4.json',out/'manifest.json')
for name in ['run1','run2','run3']:
 if not (root/name).exists():continue
 d=out/name;d.mkdir(exist_ok=True)
 for file in (root/name).iterdir():
  if file.is_file():shutil.copy2(file,d/file.name)
u=Path.home()/'e3-t5-f952-20261123/upstream';nro=Path.home()/'e3-t8-videocore-20261123/nro/me1-t8-videocore-replay.nro'
summary=dict(source_sha256={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [p/'renderer/switch_videocore/abi/backend.cpp',p/'tests/t8b_native/main.cpp',p/'tests/t8b_native/readback.cpp']},upstream_revision=subprocess.run(['git','-C',str(u),'rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip(),upstream_status=subprocess.run(['git','-C',str(u),'status','--porcelain'],capture_output=True,text=True,check=True).stdout,accepted_nro_sha256=hashlib.sha256(nro.read_bytes()).hexdigest(),native_result=json.loads((root/'run3/result.json').read_text()),raw_sha256=hashlib.sha256((root/'run3/target.rgba').read_bytes()).hexdigest())
manifest=json.loads((out/'manifest.json').read_text());summary['input_submits']=manifest['submits'];summary['total_dcb_dwords']=sum(x['dcb_bytes']//4 for x in manifest['submits']);summary['source_capture']=manifest['capture']
assert summary['accepted_nro_sha256']=='eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f';(out/'summary.json').write_text(json.dumps(summary,indent=2));print(out)
