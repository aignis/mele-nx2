"""Bind bounded scene observations to the verified T3168 identity; scene failure does not stop manual CP."""
import json,sys,re
from pathlib import Path
def read(identity,paths):
 if identity.get('kind')!='identity' or identity.get('schema')!=1:raise ValueError('T3168 identity record required')
 if any(re.fullmatch('[0-9a-f]{32}',identity.get(k,''))is None for k in ['build','run']):raise ValueError('invalid T3168 build/run')
 if any(type(identity.get(k))is not int or identity[k]<=0 for k in ['capture','generation']):raise ValueError('invalid T3168 capture/generation')
 marker=identity.get('marker',{})
 if any(type(marker.get(k))is not int or marker[k]<=0 for k in ['tramo','timestamp_ns']):raise ValueError('invalid T3168 marker')
 phases={};reasons=[]
 for path in paths:
  row=json.loads(Path(path).read_text());phase=row.get('phase')
  if row.get('kind')!='scene'or row.get('schema')!=1 or phase not in [0,1,2]or phase in phases:raise ValueError('invalid or duplicate scene phase')
  if any(row.get(k)!=identity[k] for k in ['build','run']):raise ValueError('scene belongs to another build/run')
  if phase==2 and any(row.get(k)!=identity[k] for k in ['marker','capture','generation']):raise ValueError('scene mark/capture/generation does not match T3168')
  phases[phase]=row
 if set(phases)!={0,1,2}:reasons.append('missing_menu_loading_or_mark_observation')
 mark=phases.get(2,{});obs=mark.get('observation',{})
 identified=bool(mark.get('identity_valid')and mark.get('memory_anchors_match')and obs.get('valid'))
 return dict(identity_verified=True,scene_identified=identified,scene_ready=None,phases_complete=not reasons,reasons=reasons,mark_rejections=obs.get('rejections',[]),world_info_reason=obs.get('world_info_reason','missing_mark'),properties=obs.get('properties',[]),manual_cp_may_continue=True,observations=phases)
if __name__=='__main__':
 identity=json.loads(Path(sys.argv[1]).read_text());result=read(identity,[Path(p)for p in sys.argv[3:]]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2));print('identity_verified',result['identity_verified'],'scene_identified',result['scene_identified'])
