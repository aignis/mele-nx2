import os
from pathlib import Path
import json,gzip,collections
R=Path('V:/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation')
snapshots=[];s=None
with gzip.open(O/'device/startup.log.gz','rt',errors='replace') as f:
 for line in f:
  if line.startswith('T1964_TRACK '):
   x=dict(v.split('=',1) for v in line.split()[1:]);s=dict(index=len(snapshots),track=x,owners={});snapshots.append(s)
  elif line.startswith('T1964_OWNER '):
   x=dict(v.split('=',1) for v in line.split()[1:]);key=(x['caller'],int(x['n']),int(x['route']));assert key not in s['owners'];s['owners'][key]=(int(x['live']),int(x['blocks']))
assert snapshots
for s in snapshots:
 t=s['track'];assert t['live']==t['heap_live']==t['scanned_live'],t;assert t['blocks']==t['heap_blocks']==t['scanned_blocks'],t
 for k in ['missing_free','overflow','duplicate','group_lost']:assert int(t[k])==0,t
 assert sum(x[0] for x in s['owners'].values())==int(t['live'])
 assert sum(x[1] for x in s['owners'].values())==int(t['blocks'])
b=next(s for s in snapshots if s['track']['phase']=='guest_0x0');e=snapshots[-1]
deltas=[];callers=collections.defaultdict(lambda:[0,0,0,0])
for k in b['owners'].keys()|e['owners'].keys():
 old=b['owners'].get(k,(0,0));now=e['owners'].get(k,(0,0));delta=[now[i]-old[i] for i in range(2)]
 deltas.append(dict(caller=k[0],requested=k[1],route=k[2],live=now[0],blocks=now[1],delta_live=delta[0],delta_blocks=delta[1]))
 c=callers[k[0]];c[0]+=delta[0];c[1]+=delta[1];c[2]+=now[0];c[3]+=now[1]
deltas.sort(key=lambda x:x['delta_live'],reverse=True)
result=dict(task='T1966',tracking='COMPLETE_ALL_CUTS',snapshots=[dict(index=s['index'],track=s['track'],groups=len(s['owners'])) for s in snapshots],baseline=b['index'],end=e['index'],delta_live=int(e['track']['live'])-int(b['track']['live']),delta_blocks=int(e['track']['blocks'])-int(b['track']['blocks']),by_caller=[dict(caller=k,delta_live=v[0],delta_blocks=v[1],live=v[2],blocks=v[3]) for k,v in sorted(callers.items(),key=lambda kv:kv[1][0],reverse=True)],by_exact_size=deltas,limits=['Attribution is latest successful malloc-family caller; checked wrapper 0x164a280 resolved one level through proven stack layout; not semantic owning object','Same-object core internal allocation/free covered by outer realloc replacement','Unknown callers counted explicitly per snapshot','No functional restoration claim from heap ownership'])
(O/'live-owners.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['tracking','delta_live','delta_blocks']}));print(json.dumps(result['by_caller'][:12],indent=2));print(json.dumps(result['by_exact_size'][:12],indent=2))
