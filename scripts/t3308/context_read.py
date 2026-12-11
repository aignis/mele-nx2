"""Read current native T3296/T3298 outputs without inventing phase/cut fields."""
import json,hashlib
from pathlib import Path

def read(directory):
 d=Path(directory);out=dict(scene_complete=False,image_complete=False,global_complete=False,gaps=[],sources={})
 for name in ['point.json','scene.json','scene.ppm']:
  p=d/name
  if p.exists():out['sources'][name]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)
 try:
  point=json.loads((d/'point.json').read_text());out['scene']=point
  out['scene_snapshot_valid']=point['point_status']=='complete' and point['point_accepted']is True
  if point['scene_ready']is None:out['gaps'].append('T3296 scene readiness unknown; no root/phase/cut identity in point-status JSON')
 except (KeyError,ValueError,OSError)as e:out['gaps'].append('scene: '+str(e))
 try:
  r=json.loads((d/'scene.json').read_text());identity=json.loads((d/'off-autobench.jsonl').read_text().splitlines()[0]);assert r['build']==identity['build'] and r['run']==identity['run'] and r['mark']==identity['marker']['tramo'];out['image_root_identity_valid']=True;data=(d/'scene.ppm').read_bytes();head,payload=data.split(b'\n255\n',1);magic,dimensions=head.split(b'\n');w,h=map(int,dimensions.split())
  assert magic==b'P6' and (w,h)==(r['width'],r['height']) and len(payload)==w*h*3
  hash_=14695981039346656037
  for v in payload:hash_=((hash_^v)*1099511628211)&((1<<64)-1)
  assert r['hash_algorithm']=='fnv1a64_rgb_payload' and f'{hash_:016x}'==r['hash'] and r['image_closed']is True
  out['image']=r;out['image_payload_valid']=True
  out['gaps'].append('T3298 image receipt has no phase/epoch/generation or RV_FRAME cut; ordinal before present is not completed presentation')
 except (KeyError,ValueError,OSError,AssertionError)as e:out['image_payload_valid']=False;out['gaps'].append('image invalid: '+str(e))
 return out

