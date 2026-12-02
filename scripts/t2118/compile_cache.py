"""Compile the actual metadata serialization consumer for the Switch candidate."""
from pathlib import Path
import subprocess,json,hashlib,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');W=Path('/tmp/me1-build/t2118-cache');W.mkdir(parents=True,exist_ok=True);p=O/'candidate/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'
cmd=json.loads((O/'compile-results.json').read_text())[0]['command'];cmd[cmd.index('-c')+1]=str(p);cmd[cmd.index('-o')+1]=str(W/'serialization.o');before=hashlib.sha256(p.read_bytes()).hexdigest();t=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True);(O/'cache-compile.log').write_text(r.stdout+r.stderr);result=dict(command=cmd,source_sha256=before,source_unchanged=hashlib.sha256(p.read_bytes()).hexdigest()==before,compile_exit_code=r.returncode,seconds=time.monotonic()-t,ready=False)
if r.returncode==0:result['object_sha256']=hashlib.sha256((W/'serialization.o').read_bytes()).hexdigest()
(O/'cache-compile-result.json').write_text(json.dumps(result,indent=2));print('compile',r.returncode,(r.stdout+r.stderr)[-2300:])
