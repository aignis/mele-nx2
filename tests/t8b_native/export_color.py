from pathlib import Path
import json,shutil,hashlib,subprocess
p=Path(__file__).resolve().parents[2];h=Path.home();r=h/'e3-t8b-nodrain-native-20261123';out=Path('/mnt/v/masseffect/me1-sw2/out/e3-t8b-nodrain-color-20261123');out.mkdir(exist_ok=True)
for frame in ['2268','1686']:
 src=r/('color-'+frame);dst=out/frame;dst.mkdir(exist_ok=True)
 for f in src.iterdir():
  if f.is_file():shutil.copy2(f,dst/f.name)
for name in ['commands.json','backend-compile.log','main-compile.log','readback-compile.log','link.log']:shutil.copy2(r/name,out/name)
source=p/'renderer/switch_videocore/abi/backend.cpp';u=h/'e3-t5-f952-20261123/upstream';diff=subprocess.run(['git','-C',str(u),'diff','--name-only','HEAD','--','src/video_core','src/shader_recompiler'],capture_output=True,text=True,check=True).stdout;assert not diff
summary=dict(backend_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),binary_sha256=hashlib.sha256((r/'native-replay').read_bytes()).hexdigest(),renderer_recompiler_changes=diff,accepted_nro_sha256=hashlib.sha256((h/'e3-t8-videocore-20261123/nro/me1-t8-videocore-replay.nro').read_bytes()).hexdigest(),scope='real Vulkan calls; immutable capture resources except deliberate post-submit command poisoning and controlled image backing writes')
(out/'summary.json').write_text(json.dumps(summary,indent=2));print(out)
