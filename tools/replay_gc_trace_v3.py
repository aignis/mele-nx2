#!/usr/bin/env python3
"""Replay E3/v3 pre-state through E2's unchanged envelope/CRC decoder.

GC_DECISION and GC_END are oracles only. Logical retirement occurs on predicted
clean eviction/JoinOverlap; traced physical bytes decrease ONLY on BUFFER_DESTROY.
The model enforces the declared scan stop, rather than copying the f952 LRU bug.
"""
import argparse
from collections import OrderedDict, Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
import sys
from read_gc_trace import iter_trace, TraceError, STATUS_KIND

LAYOUTS={2:struct.Struct('<IQQIHBB'),3:struct.Struct('<IQB3sI'),4:struct.Struct('<IQQ'),
 5:struct.Struct('<IQIQQII'),6:struct.Struct('<IIQQQQII'),7:struct.Struct('<IIQQB3s'),
 8:struct.Struct('<IIQBBHI'),9:struct.Struct('<IIB3sIQIQ'),10:struct.Struct('<IQ')}
NAMES={2:'BUFFER_CREATE',3:'BUFFER_DESTROY',4:'LRU_UPDATE',5:'JOIN_OVERLAP',6:'GC_BEGIN',
 7:'CANDIDATE_STATE',8:'GC_DECISION',9:'GC_END',10:'DMA_MARK'}

class ReplayError(TraceError):pass

@dataclass
class Buffer:
 address:int
 size:int
 lru_tick:int
 dma:bool=False


def transport_sessions(path,bank_fixture=False):
 sessions=[];current=None
 for frame in iter_trace(path):
  if frame.get('header'):
   current={'identity':frame,'events':[],'terminal':None,'warnings':[],'data_frame_bytes':0}
   sessions.append(current)
  elif 'status' in frame:
   if frame['status']['final']:
    if frame['status']['final']!=1:raise ReplayError('invalid terminal final flag')
    current['terminal']=frame['status']
  else:
   if frame['kind'] not in LAYOUTS:raise ReplayError(f'unknown v3 kind {frame["kind"]}')
   if len(frame['payload'])!=LAYOUTS[frame['kind']].size:raise ReplayError(f'invalid payload size at seq {frame["seq"]}')
   current['events'].append(frame)
   current['data_frame_bytes']+=48+len(frame['payload'])
 for session in sessions:
  events=session['events'];status=session['terminal']
  if status is None:raise ReplayError('missing terminal status')
  bad=[name for name in ('dropped_busy','dropped_queue','dropped_budget','dropped_invalid',
   'dropped_unavailable','write_failed','queued','last_errno','fsync_errors') if status[name]]
  if bad:raise ReplayError('non-lossless terminal status: '+','.join(bad))
  n=len(events)
  if any(status[name]!=n for name in ('attempted','accepted','written')):raise ReplayError('terminal event count mismatch')
  # E2 tickets may be reordered physically. E3/v3 explicitly defines the replay
  # sequence in ticket order. Preserve the original file; do not rewrite its events.
  events.sort(key=lambda event:event['seq'])
  if any(event['seq']!=i for i,event in enumerate(events,1)):raise ReplayError('event sequence gap')
  observed=session['data_frame_bytes']
  if status['bytes_accepted']!=observed or status['bytes_written']!=observed:
   build=session['identity']['build'].rstrip('\0 ')
   run=session['identity']['run'].rstrip('\0 ')
   if (bank_fixture and build=='t8-gc-preventive-host' and run=='t8-gc-trace-bank' and
       status['bytes_accepted']==status['bytes_written']==0):
    session['warnings'].append('E3 host fixture leaves byte counters zero and uses fflush, not the production E2 sink; no byte-counter/durability certification')
   else:raise ReplayError('terminal byte counters do not match data frames (bank exception requires --bank-fixture)')
 return sessions


class Model:
 def __init__(self,lru_mode='schema-v3'):
  self.buffers={};self.slots={};self.lru=OrderedDict();self.retired={};self.last_gen=0
  self.last_gc=0;self.gc=None;self.passes=[];self.issues=[];self.live=0;self.peak=0
  self.ledger=[];self.fusions={};self.at=None;self.lru_mode=lru_mode
 def issue(self,category,expected,recorded,**extra):
  self.issues.append(dict(category=category,seq=self.at['seq'],submit=self.at['submit'],
                          computed=expected,recorded=recorded,**extra))
 def need(self,condition,message):
  if not condition:raise ReplayError(f'seq={self.at["seq"]}: {message}')
 def get(self,key):
  self.need(key in self.buffers,f'unknown live buffer {key}');return self.buffers[key]
 def memory(self,event,key,delta):
  self.live+=delta;self.peak=max(self.peak,self.live)
  self.ledger.append({'seq':self.at['seq'],'submit':self.at['submit'],'event':event,
   'id':key[0],'gen':key[1],'delta':delta,'live_bytes':self.live,'peak_bytes':self.peak})
 def retire(self,key,cause,gc_id=None):
  self.need(key in self.lru,f'buffer {key} already logically retired')
  del self.lru[key];self.retired[key]={'cause':cause,'gc_id':gc_id,'seq':self.at['seq']}
 def feed(self,event):
  self.at=event;kind=event['kind'];f=LAYOUTS[kind].unpack(event['payload']);tick=event['submit']
  if kind==2:
   bid,gen,address,size,usage,dedicated,reserved=f;key=(bid,gen)
   self.need(not self.gc,'BUFFER_CREATE inside active GC not supported')
   self.need(bid not in self.slots and gen>self.last_gen and size>0 and usage<=3 and dedicated<=1 and reserved==0,'invalid creation identity/fields')
   self.last_gen=gen;self.buffers[key]=Buffer(address,size,tick);self.slots[bid]=gen;self.lru[key]=tick
   self.memory(NAMES[kind],key,size)
  elif kind==3:
   bid,gen,cause,reserved,size=f;key=(bid,gen);b=self.get(key)
   self.need(reserved==bytes(3) and cause<=2 and size==b.size,'invalid physical destruction')
   if cause<2:
    self.need(key in self.retired and self.retired[key]['cause']==cause,'physical destroy lacks predicted retirement of same cause')
   elif key in self.lru:self.retire(key,2)
   self.retired.pop(key,None);self.buffers.pop(key);self.slots.pop(bid)
   self.memory(NAMES[kind],key,-size)
  elif kind==4:
   bid,gen,lru_tick=f;key=(bid,gen);b=self.get(key)
   self.need(not self.gc and key in self.lru and lru_tick==tick,'invalid LRU_UPDATE')
   self.need(lru_tick>=b.lru_tick,'LRU tick regression')
   # Schema says tie by update seq. The optional runtime diagnostic applies
   # f952's no-op for equal ticks. Neither mode sees recorded victims.
   if self.lru_mode=='schema-v3' or lru_tick>b.lru_tick:self.lru.move_to_end(key)
   b.lru_tick=lru_tick;self.lru[key]=lru_tick
  elif kind==5:
   new_id,new_gen,old_id,old_gen,address,size,absorbed=f
   new_key=(new_id,new_gen);old_key=(old_id,old_gen);new=self.get(new_key);old=self.get(old_key)
   self.need(not self.gc and new_key!=old_key and new_key in self.lru,'invalid logical join')
   self.need((new.address,new.size)==(address,size) and old.size==absorbed,'join size/address mismatch')
   self.need(address<=old.address and old.address+absorbed<=address+size,'absorbed buffer outside replacement')
   new.dma|=old.dma;self.retire(old_key,1);self.memory(NAMES[kind],old_key,0)
   fusion=self.fusions.setdefault(new_key,{'id':new_id,'gen':new_gen,'new_size':size,
    'create_seq':next(x['seq'] for x in reversed(self.ledger) if x['event']=='BUFFER_CREATE' and (x['id'],x['gen'])==new_key),
    'absorbed':[],'absorbed_bytes':0,'local_peak_bytes':size})
   fusion['absorbed'].append({'id':old_id,'gen':old_gen,'bytes':absorbed,'join_seq':event['seq']})
   fusion['absorbed_bytes']+=absorbed;fusion['local_peak_bytes']+=absorbed
  elif kind==6:
   gc_id,flags,total,minimum,critical,age,quota,limit=f
   self.need(not self.gc and gc_id>self.last_gc and flags<=3 and age<=tick and quota>0 and limit>0,'invalid GC_BEGIN configuration')
   force=bool(flags&1);aggressive=bool(flags&2)
   self.need((force or total>=minimum) and aggressive==(force or total>=critical),'GC_BEGIN contradicts threshold/aggressive inputs')
   self.last_gc=gc_id;cutoff=tick-age
   # Source and schema require an ascending LRU list. Stop at first recent node.
   keys=[]
   for key,lru_tick in self.lru.items():
    if lru_tick>cutoff:break
    keys.append(key)
   self.gc={'gc_id':gc_id,'submit':tick,'begin_seq':event['seq'],
    'config':dict(flags=flags,total_used_memory=total,min_gc_memory=minimum,critical_gc_memory=critical,
                  ticks_to_destroy=age,max_deletions=quota,scan_limit=limit),
    'eligible_lru':keys,'remaining_quota':quota,'processed':0,'pending':None,
    'predictions':[],'oracles':[],'evicted_bytes':0,'omitted_bytes':0,
    'evicted_count':0,'omitted_count':0,'live_bytes_at_begin':self.live}
  elif kind==7:
   gc_id,bid,gen,lru_tick,exclusions,reserved=f;key=(bid,gen);g=self.gc
   self.need(g and gc_id==g['gc_id'] and tick==g['submit'] and g['pending'] is None,'candidate outside GC or missing prior oracle')
   pos=g['processed'];cfg=g['config']
   self.need(g['remaining_quota']>0 and pos<cfg['scan_limit'] and pos<len(g['eligible_lru']),'candidate exceeds independently reconstructed traversal')
   expected_key=g['eligible_lru'][pos]
   self.need(key==expected_key,f'LRU order mismatch: computed {expected_key}, candidate {key}')
   b=self.get(key)
   self.need(reserved==bytes(3) and exclusions&~63==0 and lru_tick==b.lru_tick,'candidate eligibility/LRU metadata mismatch')
   self.need(not b.dma or exclusions&8,'candidate lost persistent/inherited DMA exposure')
   # Selection is computed and logical state changes BEFORE reading GC_DECISION.
   decision=int(exclusions==0);reason=0 if decision else exclusions
   prediction={'gc_id':gc_id,'id':bid,'gen':gen,'decision':decision,'reason':reason,'bytes':b.size,
               'candidate_seq':event['seq']}
   g['predictions'].append(prediction);g['pending']=prediction;g['processed']+=1
   if decision:
    g['remaining_quota']-=1;g['evicted_count']+=1;g['evicted_bytes']+=b.size
    self.retire(key,0,gc_id);self.memory('PREDICTED_GC_EVICTION',key,0)
   else:g['omitted_count']+=1;g['omitted_bytes']+=b.size
  elif kind==8:
   gc_id,bid,gen,decision,reason,reserved,size=f;g=self.gc
   self.need(g and g['pending'] is not None and gc_id==g['gc_id'] and tick==g['submit'] and reserved==0,'oracle without prior prediction')
   actual=dict(gc_id=gc_id,id=bid,gen=gen,decision=decision,reason=reason,bytes=size)
   prediction=g['pending'];computed={k:prediction[k] for k in actual}
   if computed!=actual:self.issue('GC_DECISION',computed,actual,candidate_seq=prediction['candidate_seq'])
   g['oracles'].append(actual);g['pending']=None
  elif kind==9:
   gc_id,candidates,stop,reserved,ec,eb,oc,ob=f;g=self.gc
   self.need(g and gc_id==g['gc_id'] and tick==g['submit'] and g['pending'] is None and reserved==bytes(3),'invalid GC_END')
   processed=g['processed'];cfg=g['config'];available=len(g['eligible_lru'])
   if g['remaining_quota']==0:expected_stop=0;visits=processed
   elif processed==cfg['scan_limit'] and available>processed:expected_stop=1;visits=processed+1
   else:
    self.need(processed==available,'GC_END before all independently required candidate states')
    expected_stop=2;visits=processed
   expected={'candidates':visits,'stop_reason':expected_stop,'evicted_count':g['evicted_count'],
             'evicted_bytes':g['evicted_bytes'],'omitted_count':g['omitted_count'],'omitted_bytes':g['omitted_bytes']}
   actual=dict(zip(expected,(candidates,stop,ec,eb,oc,ob)))
   if expected!=actual:self.issue('GC_END',expected,actual,gc_id=gc_id,
       processed_candidates=processed,eligible_lru_count=available,
       note='computed visits include the first scan-limit guard probe, which has no CANDIDATE_STATE')
   predicted=[(r['id'],r['gen'],r['bytes']) for r in g['predictions'] if r['decision']==1]
   recorded=[(r['id'],r['gen'],r['bytes']) for r in g['oracles'] if r['decision']==1]
   g.update(end_seq=event['seq'],computed_end=expected,recorded_end=actual,
            predicted_victims=predicted,recorded_victims=recorded,victims_match=predicted==recorded,
            live_bytes_at_end=self.live)
   del g['pending'];self.passes.append(g);self.gc=None
  elif kind==10:
   key=f;self.need(not self.gc and key in self.lru,'DMA_MARK outside active cache');self.get(key).dma=True
 def finish(self):
  if self.gc:raise ReplayError('trace ends inside GC')
  return {'passes':self.passes,'issues':self.issues,'first_discrepancy':self.issues[0] if self.issues else None,
   'traced_physical_bytes':{'units':'BUFFER_CREATE.size requested cache-buffer bytes, not total VMA allocation/driver budget',
    'peak':self.peak,'final_live':self.live,'final_live_count':len(self.buffers),
    'retired_not_destroyed_count':len(self.retired),'ledger':self.ledger},'fusions':list(self.fusions.values())}


def replay(path,bank_fixture=False,lru_mode='schema-v3'):
 sessions=transport_sessions(path,bank_fixture);out=[]
 for session in sessions:
  model=Model(lru_mode)
  for event in session['events']:model.feed(event)
  item=model.finish();item.update(identity=session['identity'],transport_status=session['terminal'],
   warnings=session['warnings'],event_count=len(session['events']),data_frame_bytes=session['data_frame_bytes'],
   event_counts=dict(Counter(NAMES[r['kind']] for r in session['events'])))
  out.append(item)
 first=next((s['first_discrepancy'] for s in out if s['first_discrepancy']),None)
 return {'schema_version':3,'trace_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),
  'lru_mode':lru_mode,'all_comparisons_match':first is None,'first_discrepancy':first,
  'bank_only':bank_fixture,'console_calibrated':False,'sessions':out}


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('trace');p.add_argument('--bank-fixture',action='store_true')
 p.add_argument('--lru-mode',choices=['schema-v3','runtime-f952'],default='schema-v3')
 args=p.parse_args()
 try:result=replay(args.trace,args.bank_fixture,args.lru_mode)
 except (TraceError,OSError,struct.error,UnicodeError) as e:
  print(json.dumps({'error':str(e)}),file=sys.stderr);return 2
 print(json.dumps(result,indent=2));return 0 if result['all_comparisons_match'] else 2
if __name__=='__main__':sys.exit(main())
