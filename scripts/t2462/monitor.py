"""Offline validator for E1 normalized active snapshots; no transport or execution."""
import json, math, struct, sys
PHASES=('left','neutral-after-left','right','neutral-after-right')
def validate(rows, before_arm, movement=1.0, neutral_drift=1.0):
 if not math.isfinite(movement) or movement<=0 or not math.isfinite(neutral_drift) or neutral_drift<0: raise ValueError('thresholds')
 if [r['phase'] for r in rows] != sorted([r['phase'] for r in rows], key=PHASES.index): raise ValueError('phase order')
 if before_arm['boundary']!='before-arm' or before_arm['sampler_armed'] is not False: raise ValueError('missing pre-arm boundary')
 if not before_arm['host_monotonic']<=before_arm['capture_end']<=before_arm['arm_request'] or before_arm['arm_request']-before_arm['capture_end']>.5: raise ValueError('unbounded pre-arm boundary')
 if before_arm['arm_request']>=rows[0]['host_monotonic']: raise ValueError('arm after first active sample')
 anchor=before_arm
 identity=None;last_flip=None;last_time=None
 for phase in PHASES:
  group=[r for r in rows if r['phase']==phase]
  if len(group)<2: raise ValueError('missing phase endpoints: '+phase)
  positions=[];delivered=0
  for r in group:
   w=r['witness']; key=tuple(w[k] for k in ('world','controller','pawn'))
   if w['status']!='PASS_TYPED_RESTORATION' or w['logical_map']!='MapNOR01' or not w['property_metadata_checked']: raise ValueError('typed restoration')
   if any(int(v,0)==0 for v in key): raise ValueError('null identity')
   if identity is None: identity=key
   if key!=identity: raise ValueError('identity changed')
   # semantic-reader PASS includes reciprocal pawn/controller checks; never infer LocalPlayer+0x70.
   xyz=struct.unpack('<fff',bytes.fromhex(w['transform_hex'])[:12])
   if not all(math.isfinite(v) for v in xyz): raise ValueError('nonfinite transform')
   positions.append(xyz)
   flip=r['counters']['vo_flips'];now=r['host_monotonic']
   if last_flip is not None and (flip<=last_flip or now<=last_time): raise ValueError('no frame/time progress')
   last_flip,last_time=flip,now
   expected=0 if phase=='left' else 255 if phase=='right' else 128
   if r['pad']['lx']!=expected or r['pad']['buttons']!=0 or not r['pad']['returned_buffer_verified']: raise ValueError('input not delivered')
   delivered+=r['pad']['successful_reads']
  if delivered<=0: raise ValueError('no consumed HLE reads')
  distance=math.dist(positions[0],positions[-1])
  if phase in ('left','right'):
   w=anchor['witness']
   if w['status']!='PASS_TYPED_RESTORATION' or not w['property_metadata_checked'] or w['logical_map']!='MapNOR01': raise ValueError('anchor not typed')
   if tuple(w[k] for k in ('world','controller','pawn'))!=identity: raise ValueError('anchor identity')
   if anchor['host_monotonic']>=group[0]['host_monotonic'] or anchor['counters']['vo_flips']>=group[0]['counters']['vo_flips']: raise ValueError('anchor chronology')
   xyz=struct.unpack('<fff',bytes.fromhex(w['transform_hex'])[:12])
   if not all(math.isfinite(v) for v in xyz): raise ValueError('anchor transform')
   distance=math.dist(xyz,positions[-1])
  if phase=='neutral-after-left':anchor=group[-1]
  if phase in ('left','right') and distance<movement: raise ValueError('no displacement')
  if phase.startswith('neutral') and distance>neutral_drift: raise ValueError('neutral drift')
 return {'status':'PASS_ACTIVE_ROUTE','phases':4,'scope':'HLE delivery plus pawn displacement; no audio or clean-exit accreditation'}
if __name__=='__main__':
 print(json.dumps(validate([json.loads(l) for l in open(sys.argv[1]) if l.strip()],json.load(open(sys.argv[2])))))
