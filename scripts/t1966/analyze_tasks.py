import os
from pathlib import Path
import json,gzip,subprocess,bisect,collections,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');m=json.loads((O/'manifest.json').read_text());binary=m['binary']['path']
lines=[]
with gzip.open(O/'device/startup.log.gz','rt',errors='replace') as f:
 for line in f:
  if line.startswith(('T1964_PROGRESS ','T1964_POOL ','T1964_TASK ','T1964_THREAD_PC ','T1964_OS_STAT ','T1964_OS_WAIT ')):lines.append(line.strip())
def kv(s):return dict(x.split('=',1) for x in s.split()[1:] if '=' in x)
progress=[kv(s) for s in lines if s.startswith('T1964_PROGRESS ')];pools=[kv(s) for s in lines if s.startswith('T1964_POOL ')];contexts=[kv(s) for s in lines if s.startswith('T1964_THREAD_PC ')]
syms=[]
p=subprocess.Popen(['aarch64-linux-gnu-nm','-n',binary],stdout=subprocess.PIPE,text=True)
for line in p.stdout:
 s=line.split()
 if len(s)==3 and s[1] in ['t','T']:syms.append((int(s[0],16),s[2]))
assert p.wait()==0;syms.sort();addresses=[x[0] for x in syms]
for x in contexts:
 pc=int(x['host_pc'],16);i=bisect.bisect_right(addresses,pc)-1;x['symbol']=syms[i][1] if i>=0 else '?';x['offset']=hex(pc-addresses[i]) if i>=0 else '?';x['tid_decimal']=int(x['tid'],16)
assert progress
rejects=[x for x in progress if x['phase'].startswith('heap_reject')]
result=dict(task='T1966',source_commit=m['source_commit'],binary_sha256=m['binary']['sha256'],progress=progress,pool_at_reject=pools,thread_contexts=contexts,os_stat=[s for s in lines if s.startswith('T1964_OS_')],task_samples=[kv(s) for s in lines if s.startswith('T1964_TASK ')],rejects=rejects,limits=['Only decompression task producers at 0x6dd4d4/0x6dd580 instrumented','Decompressor counters include standalone callers; task post-decompress stage is separately observed','Native signals capture raw registers; guest interpretation only valid in lifted code','OS snapshots taken while existing heap lock is held at rejection; heap-wait states may reflect observation','Array fields beyond P+0x10 and P+0x30 are candidate layout, not semantic proof','Signals have no wait-for-all barrier; missing contexts visible by comparing stat TIDs and received contexts'])

last=rejects[-1]
for k in ['missing','overflow','read_fail','bad_order']:assert int(last[k])==0,last
assert int(last['waiting'])==int(last['pending'])
assert int(last['enqueue'])-int(last['enter'])==int(last['waiting'])
assert int(last['enter'])-int(last['finish'])==int(last['running'])
assert int(last['done_live'])==0
owners=json.loads((O/'live-owners.json').read_text())
alloc=[x for x in owners['by_exact_size'] if x['caller']=='0x6dd5e8']
req=sum(x['requested']*x['blocks'] for x in alloc);usable=sum(x['live'] for x in alloc);blocks=sum(x['blocks'] for x in alloc)
assert req==int(last['waiting_bytes'])+int(last['running_bytes'])
active_tasks=[x for x in result['task_samples'] if x['event']=='active_at_reject']
assert len(active_tasks)==int(last['running']) and all(x['own40']=='1' for x in active_tasks)
stat_tids={int(s.split()[1]) for s in result['os_stat'] if s.startswith('T1964_OS_STAT ')}
context_tids={x['tid_decimal'] for x in contexts}
result['context_coverage']=dict(stat_tids=len(stat_tids),received=len(context_tids),missing=sorted(stat_tids-context_tids))
result['buffer_accounting']=dict(usable_bytes=usable,requested_bytes=req,live_blocks=blocks,owned_running=len(active_tasks),owned_waiting=blocks-len(active_tasks),borrowed_waiting=int(last['waiting'])-(blocks-len(active_tasks)),completed_waiting_free=int(last['done_live']),requested_bytes_exactly_equal_waiting_plus_running=True)
# Latest sample before reject still shows consumers advancing within the backlog interval.
backlog=[x for x in progress if x['phase']=='enqueue' and int(x['waiting'])>100]
result['consumption_during_backlog']=dict(first=backlog[0],last=backlog[-1],finish_delta=int(backlog[-1]['finish'])-int(backlog[0]['finish']),enqueue_delta=int(backlog[-1]['enqueue'])-int(backlog[0]['enqueue']))
assert result['consumption_during_backlog']['finish_delta']>0
result['finding']='QUEUE_BACKLOG_WITH_ONGOING_CONSUMPTION; no completed owned buffers awaiting free at rejection'
(O/'task-progress.json').write_text(json.dumps(result,indent=2)+'\n')
print('PROGRESS',len(progress),'CONTEXTS',len(contexts));print(json.dumps(rejects,indent=2));print(json.dumps(pools,indent=2));print(json.dumps(contexts,indent=2)[:7000])
