"""T3332 evidence extension for joint-reader callers; no shared reader mutation.
read(spec) validates originals. evidence_valid is NOT joint complete/scene_ready.
"""
import json,hashlib
from pathlib import Path
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(spec):
 r=dict(evidence_valid=False,scene_coverage=False,physical_scene_verified=False,issues=[],sources={})
 try:
  identity=spec['identity']
  def get(key):
   x=spec[key];p=Path(x['path']);assert digest(p)==x['sha256'],key+' digest mismatch';r['sources'][key]=x;return p
  raw_cuts=[json.loads(l)for l in get('cuts').read_text().splitlines()];cuts=[dict(cut=x['cut'],identity=x['endpoint']['identity'],time_ns=x['endpoint']['after_tick']*1000000000//x['endpoint']['clock']['frequency_hz']) for x in raw_cuts if x.get('kind')=='common_endpoint'] if any(x.get('kind')=='common_endpoint' for x in raw_cuts) else raw_cuts;assert [x['cut']for x in cuts]==[0,1,2,3],'missing/foreign cuts'
  present_raw=[json.loads(l)for l in get('presentation_cuts').read_text().splitlines()];present=[]
  # The selected backend writes T3333 rows into the original mixed T3059 log.
  # Parse that typed stream directly; never manufacture a standalone cut file.
  if any(x.get('kind')in ('presentation_cut','presentation_cuts_closed')for x in present_raw):
   footer=[x for x in present_raw if x.get('kind')=='presentation_cuts_closed']
   assert len(footer)==1 and footer[0]['count']==4 and footer[0]['loss']==0,'presentation cut footer absent/duplicate/lost'
   assert footer[0]['capture']==identity['marker']['timestamp_ns'],'foreign presentation capture'
   present_raw=[x for x in present_raw if x.get('kind')in ('presentation_cut','presentation_cuts_closed')]

  for x in present_raw:
   if x.get('kind')=='presentation_cuts_closed':
    assert x['loss']==0 and x['count']==4,'cut loss/count';continue
   if x.get('kind')=='presentation_cut':
    e=x['endpoint'];assert not e['cpu_rc'],'failed endpoint';x=dict(x,identity=e['identity'],time_ns=e['after_tick']*1000000000//e['clock']['frequency_hz'])
   present.append(x)
  assert len(present)==4,'missing presentation cuts'
  for a,b in zip(cuts,present):
   assert a['identity']==b['identity']==identity,'foreign cut identity'
   assert (a['cut'],a['time_ns'])==(b['cut'],b['time_ns']),'foreign cut endpoint'
   assert b['valid']==1 and b['generation']==identity['generation'],'presentation unavailable/foreign'
   assert b['completed']==b['images']+b['blanks'] and b['host_sequence']==b['images'],'outcome counters incoherent'
  for a,b in zip(present,present[1:]):
   assert b['sequence']-a['sequence']==b['completed']-a['completed']+b['failed']-a['failed'],'outcome sequence mismatch'
   assert all(b[k]>=a[k]for k in ['images','blanks','failed','sequence']),'counter reversal'
  image_witness(identity,get('image'),get('image_receipt'),cuts[-1]['time_ns'],present[-1]['host_sequence'])
  scene=json.loads(get('scene_receipt').read_text())
  if scene.get('kind')=='scene':
   assert scene['schema']==1 and scene['phase']==2 and scene['identity_valid']==1,'invalid original scene receipt'
   assert all(scene[k]==identity[k] for k in ('build','run','marker','generation')),'foreign scene identity'
   assert scene['capture']==identity['marker']['timestamp_ns'],'foreign scene capture'
   assert scene['scene_ready'] is None and scene['not_performance_data'] is True,'unaccredited scene claim'
   context_scope='original_scene_observation_unaccredited'
  else:
   assert scene['identity']==identity,'foreign scene identity'
   assert scene['origin']==3 and scene['physical_scene_verified'] is False,'unaccredited scene claim'
   assert scene['scope']=='unclassified_pass_fixture','unknown scene scope'
   context_scope=scene['scope']
  r['presentation_intervals']=[dict(start_cut=a['cut'],end_cut=b['cut'],images=b['images']-a['images'],blanks=b['blanks']-a['blanks'],failed=b['failed']-a['failed'],completed=b['completed']-a['completed'],unit='observed host outcomes between native cuts; not guest frames')for a,b in zip(present,present[1:])]
  r.update(evidence_valid=True,cut_count=4,image_nonwhite=True,context_scope=context_scope,limits=['Bank-only controlled cut/presentation inputs; no NRO run.','Unclassified pass is not scene_ready or camera/save identity.','Shared T3299 reader still needs explicit contract integration.'])
 except (AssertionError,KeyError,ValueError,TypeError,OSError)as e:r['issues'].append(str(e))
 return r

def image_witness(identity,image_path,receipt,after_ns=0,minimum_sequence=0):
 image=json.loads(Path(receipt).read_text());raw=Path(image_path).read_bytes();head=raw.split(b'\n',3);assert head[0]==b'P6' and head[2]==b'255','image format'
 w,h=map(int,head[1].split());payload=head[3];assert (w,h)==(image['width'],image['height']) and len(payload)==w*h*3,'image size'
 assert (image['build'],image['run'],image['mark'])==(identity['build'],identity['run'],identity['marker']['timestamp_ns']),'foreign image identity'
 assert image['image_closed'] and image['time_ns']>=after_ns,'image missing/unclosed/inside windows'
 assert image['sequence']>=minimum_sequence,'foreign image sequence'
 assert any(b!=255 for b in payload),'white image'
 assert image['hash_algorithm']=='fnv1a64_rgb_payload','unknown image hash'
 hv=14695981039346656037
 for b in payload:hv=((hv^b)*1099511628211)&((1<<64)-1)
 assert image['hash']==f'{hv:016x}','image payload hash'
 return dict(identity=identity,image_nonwhite=True,physical_scene_verified=False,scope="visual_image_only")

