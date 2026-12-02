"""Summarize private raw witnesses; never equate a package name with restoration."""
from pathlib import Path
import json,hashlib,struct,zlib,sys
R=Path('V:/masseffect/me1-sw2');O=R/'out'/sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
raw=O/'device/t1984-state.jsonl'
if not raw.exists():raw=O/'state-live.jsonl'
lines=raw.read_text(encoding="utf-8").splitlines();states=[json.loads(s) for s in lines if s.endswith('}')]
original=R/'out/thor-console-saves-20261202/268435457/M1.John00@01/John00_01.ps4sav'
payload=zlib.decompress(original.read_bytes()[24:]);at=payload.index(b'MapNOR01\0');pose=payload[at+13:at+25]
result=dict(task='T1984',hito=97,raw_witness_sha256=sha(raw),manual_save_sha256=sha(original),expected_logical_map='MapNOR01',saved_pose_raw=pose.hex(),saved_pose_floats=list(struct.unpack('<fff',pose)),pose_derivation='12 bytes at decompressed manual save MapNOR01 NUL +4; equality alone is not semantic attribution',states=[],claims=dict(Normandy=False,restored_transform=False,Switch_changed=False,profiling=False))
for w in states:
 source=bytes.fromhex(w.get('source',{}).get('hex',''))
 actors=[]
 for k,v in w.items():
  if not k.startswith('actor_') or not k.endswith('_class'):continue
  label=k[:-6];data=bytes.fromhex(w.get(label,{}).get('hex',''));identity=w.get(label+'_identity',{})
  actors.append(dict(label=label,identity=identity,classes=v,pose_match_offset=data.find(pose)))
 result['states'].append(dict(monotonic=w['monotonic'],phase=w['guest_pc'],neutral=w['neutral'],world=w.get('world_identity'),source=w.get('source_identity'),source_pose_match_offset=source.find(pose),source_fnames={k:v for k,v in w.items() if k.startswith('source_fname_') and v!='None'},actor_count=w.get('actor_count'),actors=actors))
result['limits']=['A source MapNOR01 FName and saved position are loaded content, not applied pawn state.','Actor list covers persistent level, not every streaming level; class names and read failures retained.','No CPU sampling or alternate route; inherited heap diagnosis is not repeated.']
(O/'restoration-analysis.json').write_text(json.dumps(result,indent=2)+'\n')
last=result['states'][-1];print('states',len(states),'last',last['phase'],last['world'],'actor_count',last['actor_count']);print('fnames',last['source_fnames']);print('source pose match',last['source_pose_match_offset']);print('actors',[(x['identity'].get('names'),x['classes'],x['pose_match_offset']) for x in last['actors']])
