"""Offline reduction of existing THOR-2 samples. No ADB or guest execution."""
from pathlib import Path
import json,sys,statistics,re,hashlib
R=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
result=dict(task='T2044',denominator='one logical CPU: execution_ns / wall_ns *100; not host-total CPU',variants={},attribution='No unique limiting thread established: no critical-path, owner or frame dependency trace. Two co-hot threads; sampled lock PCs represent active user CPU, not duration blocked.')
for v in ['f0','f1a']:
 o=R/f'out/t2021-{v}';r=json.loads((o/'results.json').read_text());roles={g:[] for g in ['main','draw-submit','other']};queue={g:[] for g in roles};share=[]
 for w in r['windows']:
  total=sum(x['cpu_percent'] for x in w['threads'].values());share.append(sum(x['cpu_percent'] for x in w['threads'].values() if x['role']=='main')/total*100)
  for g in roles:
   roles[g].append(sum(x['cpu_percent'] for x in w['threads'].values() if x['role']==g))
   queue[g].append(sum(x['runqueue_ms_frame'] for x in w['threads'].values() if x['role']==g))
 top=json.loads((o/'top20.json').read_text());result['variants'][v]=dict(summary=r['summary'],cpu_percent_one_core=roles,runqueue_ms_frame=queue,main_share_process_cpu_percent=share,top20=top)
a=result['variants']['f0']['summary']['submitflip_s']['mean'];b=result['variants']['f1a']['summary']['submitflip_s']['mean'];result['cumulative']=[dict(phase='F0',**result['variants']['f0']['summary']['submitflip_s'],delta_f0_percent=0,delta_previous_percent=None),dict(phase='F1a',**result['variants']['f1a']['summary']['submitflip_s'],delta_f0_percent=100*(b/a-1),delta_previous_percent=100*(b/a-1)),dict(phase='F1',state='WAIT_VALID_E2_PACKAGE',mean=None,sd=None,delta_f0_percent=None,delta_previous_percent=None)]
(out/'interpretation.json').write_text(json.dumps(result,indent=2)+'\n')
print('OFFLINE_OK', 'delta F1a/F0',100*(b/a-1),'main process CPU share',result['variants']['f0']['main_share_process_cpu_percent'])
