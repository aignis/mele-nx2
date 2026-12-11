"""Connect original T3279 telemetry intervals and T3298 image receipt, without
promoting visual capture to scene_ready or temporal camera stability.
"""
from pathlib import Path
import importlib.util,json,re
from read import image_witness,digest
W=Path(__file__).resolve().parents[2]
def connect(identity,image_run,image,receipt):
 out=dict(accepted=False,scene_coverage=False,physical_scene_verified=False,issues=[])
 try:
  module_path=W/'scripts/t3279/read.py';s=importlib.util.spec_from_file_location('image_interval',module_path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
  r=m.analyze(image_run);out['image_intervals']=r
  assert r.get('identity')==[identity['build'],identity['run']],'foreign telemetry identity'
  assert r.get('eligible'),'image interval telemetry missing/ineligible'
  markers=set()
  for name in ['overlay.log','emergency.log','t8-telemetry.log']:
   p=Path(image_run)/name
   if p.exists():markers.update((int(n),int(ns))for n,ns in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',p.read_text(errors='replace')))
  assert markers=={(identity['marker']['tramo'],identity['marker']['timestamp_ns'])},'foreign marker'
  witness=image_witness(identity,image,receipt,identity['marker']['timestamp_ns']+100000000000)
  out.update(accepted=True,visual_witness=witness,spec_patch=dict(image_run=str(Path(image_run).resolve()),off_image_run=str(Path(image_run).resolve()),scene_receipt=dict(path=str(Path(receipt).resolve()),sha256=digest(receipt))),sources={name:dict(path=str(Path(p).resolve()),sha256=digest(p))for name,p in [('telemetry',Path(image_run)/'t8-telemetry.log'),('image',image),('receipt',receipt)]},limits=['scene_receipt here is original visual receipt; shared reader needs E2 explicit adapter, not scene_ready','T3279 windows concern OFF marked intervals, not joint CP cuts','Controlled bank pixels do not show physical scene; console readback will capture the real pre-HUD image'])
 except (ValueError,KeyError,AssertionError,TypeError,OSError)as e:out['issues'].append(str(e))
 return out
