"""Offline T993-style attribution; all percentages are sampled CPU, never call counts."""
from pathlib import Path
import bisect,collections,csv,hashlib,importlib.util,json,re,subprocess
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1189')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def fields(s):return dict(re.findall(r'(\w+)=([^\s]+)',s))
def samples(p):
 for s in p.read_text().split('sample:\n')[1:]:
  yield dict(tid=int(re.search(r'^  thread_id: (\d+)',s,re.M)[1]),time=int(re.search(r'^  time: (\d+)',s,re.M)[1]),pc=int(re.search(r'^  vaddr_in_file: (\w+)',s,re.M)[1],16),syms=re.findall(r'^\s+symbol: (.*)$',s,re.M),frames=[(int(a,16),f) for a,f in re.findall(r'vaddr_in_file: (\w+)\n\s+file: (.*)',s)])
def exclusive(s):
 sy=s['syms'];leaf=sy[0] if sy else ''
 # T993 conservative observer includes descendants. Separate other subsystems by leaf.
 if any(x in ['__wrap_me1_diag_block','perturb'] or x.startswith(('t886_','t899_')) for x in sy):return 'bank_observer_inclusive'
 if leaf in ['__wrap_hle_dispatch_frame','__wrap_pthread_mutex_lock','__wrap_pthread_mutex_unlock']:return 'bank_wrapper_self'
 if leaf.startswith(('_recomp_','recomp_lookup_')):return 'dispatch_and_guest_context_self'
 if leaf.startswith(('lift_spin_yield','lift_quota_tick')):return 'polling_helpers_self'
 if any(x.startswith(('hle_dispatch_','host_shim_','service_lock','service_can_block','lift_fast_')) for x in sy):return 'HLE_path_inclusive'
 if any('pthread_' in x or x.startswith(('sync_notify','hle_service_wait','__lll_lock','lift_cond_')) for x in sy):return 'synchronization_inclusive'
 if locate(s['pc']):return 'guest_assembly_self'
 return 'other_unresolved'
def aggregate(ss):
 own=collections.Counter();inc=collections.Counter();regions=collections.Counter();inclregions=collections.Counter();cats=collections.Counter();pcs=collections.Counter()
 for s in ss:
  own.update(s['syms'][:1]);inc.update(set(s['syms']));cats[exclusive(s)]+=1;loc=locate(s['pc']);pcs[s['pc']]+=1
  if loc:regions[loc['function']]+=1
  inclregions.update({x['function'] for pc,f in s['frames'] if f.endswith('t1174-reference') and (x:=locate(pc))})
 return dict(samples=len(ss),exclusive_categories=dict(cats),self_functions=own.most_common(60),inclusive_functions=inc.most_common(60),guest_self=regions.most_common(60),guest_inclusive_lower_bound=inclregions.most_common(60))
plan=json.loads((W/'plan.json').read_text());build=Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json');v=json.loads(build.read_text())['variants']['control'];assert sha(W/'reference84-arm64')==sha(v['binary'])==plan['sha256']
for p,h in plan['pins'].items():assert sha(p)==h,p
for p,h in v['unchanged_link_inputs'].items():assert sha(p)==h,p
# Link-map .text ranges identify actual b1 members, rather than guessing from symbol names.
mapfile=build.parent/'control/link.map';maptext=mapfile.read_text();objects=[]
for a,size,p in re.findall(r'^ \.text\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(\S+/b1/objects/\S+\.o)$',maptext,re.M):
 objects.append((int(a,16),int(a,16)+int(size,16),p))
objects.sort();ostarts=[x[0] for x in objects]
funcs=[];blocks=[]
for line in (W/'symbols.txt').read_text().splitlines():
 x=line.split();name=x[-1]
 if len(x)>=3 and x[-2]=='T' and re.fullmatch(r'_fn_0x[0-9a-f]+',name):funcs.append((int(x[0],16),name))
 if re.fullmatch(r'L_fn_0x[0-9a-f]+_loc_0x[0-9a-f]+',name):blocks.append((int(x[0],16),name))
funcs.sort();blocks.sort();fstarts=[x[0] for x in funcs];bstarts=[x[0] for x in blocks]
def locate(pc):
 oi=bisect.bisect_right(ostarts,pc)-1;fi=bisect.bisect_right(fstarts,pc)-1
 if oi<0 or fi<0:return None
 ob=objects[oi];fn=funcs[fi]
 if not(ob[0]<=fn[0]<=pc<ob[1]):return None
 end=min(ob[1],funcs[fi+1][0] if fi+1<len(funcs) else ob[1]);bi=bisect.bisect_right(bstarts,pc)-1;bb=blocks[bi] if bi>=0 and blocks[bi][0]>=fn[0] else None
 return dict(function=fn[1],host_begin=hex(fn[0]),host_end_exclusive=hex(end),object=ob[2],block=bb[1] if bb else None)
rows=[]
for name in plan['runs']:
 C=W/name;D=C/'device';r=json.loads((C/'result.json').read_text());assert r['complete'] and r['sealed'] and not r['faults'] and r['returncode']=='143' and r['stop_reason']=='intentional_after_profile'
 text=(D/'startup.log').read_text();lines=text.splitlines();marks=[fields(l) for l in lines if l.startswith('T976_BOUNDARY ')];assert [x['flip'] for x in marks]==['30','150'];tid=int((D/'guest.pid').read_text());assert all(int(x['tid'])==tid for x in marks)
 ss=list(samples(C/'samples.txt'));rec,lost=map(int,re.search(r'Samples recorded: (\d+). Samples lost: (\d+)',(D/'simpleperf.log').read_text()).groups());assert len(ss)==rec and lost==0
 assert (D/'simpleperf.returncode').read_text().strip()=='0';assert 'Recorded for 50.' in (D/'simpleperf.log').read_text()
 lo,hi=int(marks[0]['wall_ns']),int(marks[1]['wall_ns']);start=min(x['time'] for x in ss);finish=max(x['time'] for x in ss)
 assert (finish-start)/1e9>49
 # Full record retained. First 15s shown separately: report of capture01 overlapped capture02 startup.
 # Tail analysis avoids that known host reporting interference; identical rule for both captures.
 phases={'full':ss,'gate30to150':[s for s in ss if lo<=s['time']<=hi],'post_seal':[s for s in ss if s['time']>hi],'quiet_tail35s':[s for s in ss if s['time']>=start+15_000_000_000]}
 out={}
 for phase,seq in phases.items():
  out[phase]=dict(process=aggregate(seq),principal=aggregate([s for s in seq if s['tid']==tid]),span_seconds=(max((s['time'] for s in seq),default=0)-min((s['time'] for s in seq),default=0))/1e9)
 assert out['quiet_tail35s']['span_seconds']>34
 perpc=collections.Counter((s['pc'],s['tid']) for s in ss)
 with (C/'sampled-pcs.csv').open('w') as f:
  wr=csv.writer(f);wr.writerow(['host_pc','tid','samples','guest_function','guest_block','host_begin','host_end_exclusive','effective_object'])
  for (pc,t),n in perpc.most_common():
   loc=locate(pc) or {};wr.writerow([hex(pc),t,n,loc.get('function'),loc.get('block'),loc.get('host_begin'),loc.get('host_end_exclusive'),loc.get('object')])
 waits=collections.Counter();phase='startup';flips=[]
 for l in lines:
  if l.startswith('T976_BOUNDARY '):phase='gate30to150' if fields(l)['flip']=='30' else 'post_seal'
  if l.startswith('HOST_WAIT_TRACE '):
   f=fields(l);waits[(phase,f['slot'],f['name'],f['site'],f['guest_ret'],f['arg0'],f['ret'])]+=1
  if l.startswith('T886_FLIP '):flips.append(fields(l))
 row=dict(run=name,principal_tid=tid,total_samples=rec,lost=lost,boundaries=marks,profile_span_seconds=(finish-start)/1e9,phases=out,wait_trace=[dict(zip(['phase','slot','import','site','guest_return','arg0','result','trace_records'],[*k,n])) for k,n in waits.most_common()],flips=dict(first=flips[0] if flips else None,last=flips[-1] if flips else None,count=len(flips)),limits=['Inclusive functions and guest regions overlap; incomplete assembly unwind yields lower bounds only.','Trace counts are sparse records, never CPU time. Phase from log ordering, not trace timestamp.','Kernel symbols restricted; kernel CPU retained as samples.','Guest b1 range mapping uses effective link map and global function symbols. Guest block comes from closest preceding local BB label in same function, not exact x86 instruction.'])
 save(C/'attribution.json',row);rows.append(row)
 print(name,'span',row['profile_span_seconds'],'quiet',out['quiet_tail35s']['span_seconds'],'main',out['quiet_tail35s']['principal']['samples'],'regions',out['quiet_tail35s']['principal']['guest_self'][:10],flush=True)
save(W/'analysis.json',dict(task='T1189',profiles=rows,diagnostic_only=True,bank='85863e1b',selection=False,performance_comparison=False,known_interference='capture01 report ran during capture02 startup, <=15s; full profiles retained, quiet_tail35s uses common first-15s exclusion for diagnostic crosscheck, no timing comparison.',effective_objects=[dict(path=p,host_begin=hex(a),host_end=hex(b),sha256=sha(p)) for a,b,p in objects],link_map_sha256=sha(mapfile)))
