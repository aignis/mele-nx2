#!/usr/bin/env python3
"""Print the ARM64 validation dependency plan; --extract requires prior approval.
Only extracts into out/t1309/validation-arm64, never installs system packages.
"""
import argparse,hashlib,json,struct,subprocess,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'out/t1309';DEST=OUT/'validation-arm64'
PACKAGE='vulkan-validationlayers_1.3.275.0-1_arm64.deb'
URL='https://ports.ubuntu.com/ubuntu-ports/pool/universe/v/vulkan-validationlayers/'+PACKAGE
SHA256='c3817454e21b5fe580e01ff2729ebc3291c83fc5a156a5d06880e6f7dcee6198'
INDEX='https://ports.ubuntu.com/ubuntu-ports/dists/noble/universe/binary-arm64/Packages.xz'
p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');a=p.parse_args()
plan={'package':'vulkan-validationlayers','version':'1.3.275.0-1','architecture':'arm64','url':URL,'sha256':SHA256,'size':7153408,'index':INDEX,'dependencies':['libc6 >= 2.38','libgcc-s1 >= 3.0','libstdc++6 >= 13.1'],'destination':str(DEST),'system_install':False,'action_requested':a.extract}
print(json.dumps(plan,indent=2),flush=True)
if not a.extract:raise SystemExit(0)
assert not DEST.exists(),'Use a new isolated destination; do not overwrite a previous layer'
OUT.mkdir(parents=True,exist_ok=True)
data=urllib.request.urlopen(URL,timeout=60).read()
assert len(data)==plan['size'] and hashlib.sha256(data).hexdigest()==SHA256,'Package verification failed'
deb=OUT/PACKAGE;deb.write_bytes(data)
subprocess.run(['dpkg-deb','-x',str(deb),str(DEST)],check=True)
manifest=DEST/'usr/share/vulkan/explicit_layer.d/VkLayer_khronos_validation.json'
layer=json.loads(manifest.read_text());assert layer['layer']['name']=='VK_LAYER_KHRONOS_validation'
lib=DEST/'usr/lib/aarch64-linux-gnu/libVkLayer_khronos_validation.so'
with lib.open('rb') as f:header=f.read(20)
assert header[:5]==b'\x7fELF\x02' and struct.unpack('<H',header[18:20])[0]==183,'Not AArch64 ELF64'
plan.update(extracted=True,manifest=str(manifest),library=str(lib),library_sha256=hashlib.sha256(lib.read_bytes()).hexdigest(),layer_effective_in_game=False)
(OUT/'validation-layer-extraction.json').write_text(json.dumps(plan,indent=2)+'\n')
print('EXTRACTED_ONLY: layer insertion and synchronization activation still require runtime verification')
