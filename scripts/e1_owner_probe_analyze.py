#!/usr/bin/env python3
"""Analyze the single opt-in owner run; never launches guest code."""
from pathlib import Path
import argparse,re,json,collections,subprocess,csv
p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();out=a.run
lines=(out/'qemu.log').read_text().splitlines();fields=lambda s:dict(re.findall(r'(\w+)=([^ ]+)',s))
start=int(fields(next(s for s in lines if s.startswith('WG_START ')))['mono_ns']);flips=[fields(s) for s in lines if s.startswith('WG_FLIP phase=complete')];last=int(flips[-1]['mono_ns']) if flips else start
memory=[];slots=[];captures={};pending={}
for i,line in enumerate(lines,1):
 x=fields(line);x['line']=i
 if line.startswith('OWNER_MEMORY '):x['elapsed_s']=(int(x['begin_ns'])-start)/1e9;x['after_last_flip']=int(x['begin_ns'])>last;memory.append(x)
 elif line.startswith('OWNER_SLOT '):slots.append(x)
 elif line.startswith('OWNER_CAPTURE_BEGIN '):
  key=x['mono_ns'];x.update(chain=[],stops=[]);captures[key]=x;pending[x['slot']]=key
 elif line.startswith('OWNER_CHAIN '):captures[x['capture_ns']]['chain'].append(x)
 elif line.startswith('OWNER_CHAIN_STOP '):
  if 'capture_ns' in x:captures[x['capture_ns']]['stops'].append(x)
 elif line.startswith('OWNER_CAPTURE_END '):
  key=pending.pop(x['slot'],None)
  if key:captures[key]['end']=x
mem_by_time={x['begin_ns']:x for x in memory}
for x in slots:
 m=mem_by_time.get(x['mono_ns']);x['record_consistent']=bool(m and x.get('coherent')!='0' and int(x.get('seq','1'))%2==0 and int(x.get('since_ns','0'))<=int(m['end_ns']));x['after_last_flip']=int(x['mono_ns'])>last
cap=list(captures.values());post=[x for x in memory if x['after_last_flip']];postcap=[x for x in cap if int(x['mono_ns'])>last]
manifest=json.loads((out/'results.json').read_text());pcs=sorted(set(x[k] for x in cap for k in ['host_pc','host_lr']))
res=subprocess.check_output(['llvm-addr2line-19','-f','-e',manifest['binary'],*pcs],text=True).splitlines();symbols={p:dict(symbol=res[2*i],source=res[2*i+1]) for i,p in enumerate(pcs)}
for x in cap:
 x['host_symbols']={k:symbols[x[k]] for k in ['host_pc','host_lr']};x['after_last_flip']=int(x['mono_ns'])>last
 x['usable_hle_chain']=bool(x.get('source')=='hle_entry' and x.get('record_ready')=='1' and x.get('end',{}).get('endpoints_equal')=='1' and x.get('chain') and all(y['pair_equal']=='1' for y in x['chain']))
summary=dict(start_mono_ns=start,last_flip=flips[-1] if flips else None,run_seconds=manifest['elapsed_seconds'],stop=manifest['stop'],native_workers=manifest['native_workers'],errors=manifest['errors'],conflicting_pids=manifest['conflicting_pids'],memory_samples=len(memory),postflip_memory_samples=len(post),postflip_ownership=collections.Counter(x['word0']+'/'+x['depth0']+'/'+x['owner_slot'] for x in post),postflip_memory_endpoints_equal=sum(x['endpoints_equal']=='1' for x in post),postflip_memory_consistent=sum(x['coherent']=='1' for x in post),postflip_captures=len(postcap),postflip_usable_hle_chains=sum(x['usable_hle_chain'] for x in postcap),postflip_capture_sources=collections.Counter(x['source'] for x in postcap),postflip_hle_returns=collections.Counter(x['hle_ret'] for x in postcap if x['source']=='hle_entry'),postflip_frame_returns=collections.Counter(y['ret'] for x in postcap if x['usable_hle_chain'] for y in x['chain'] if y['code_range']=='1'),slot_record_busy=sum(x.get('reason')=='record_busy' for x in slots),slot_record_inconsistencies=sum(not x['record_consistent'] and x.get('reason')!='record_busy' for x in slots),sampling_note='individual seqlocks and equal memory endpoints; ABA and changes between samples remain possible; no globally atomic snapshot')
for name,data in [('owner-memory.json',memory),('slot-observations.json',slots),('owner-captures.json',cap),('owner-summary.json',summary)]: (out/name).write_text(json.dumps(data,indent=2)+'\n')
with (out/'owner-memory.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for x in memory for k in x)),lineterminator='\n');w.writeheader();w.writerows(memory)
print(json.dumps(summary,indent=2))
