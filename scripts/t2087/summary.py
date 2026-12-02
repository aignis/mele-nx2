"""Reduce existing paired samples/windows; never rerun the game."""
import csv
import json
from pathlib import Path
import re
import statistics
import struct

R=Path('V:/masseffect/me1-sw2');O=R/'out/t2087-light-bridge';T=O/'thor'

def elf(path):
 with path.open('rb') as f:
  h=f.read(64);shoff=struct.unpack_from('<Q',h,40)[0];ent,n,strings=struct.unpack_from('<HHH',h,58)
  f.seek(shoff);headers=[struct.unpack_from('<IIQQQQIIQQ',f.read(ent)) for _ in range(n)]
  def content(sh):f.seek(sh[4]);return f.read(sh[5])
  names=content(headers[strings]);sections={names[sh[0]:].split(b'\0')[0].decode():sh for sh in headers}
  sym=sections['.symtab'];names=content(headers[sym[6]]);raw=content(sym);symbols={}
  for i in range(0,len(raw),sym[9]):
   name,info,other,index,value,size=struct.unpack_from('<IBBHQQ',raw,i)
   symbols[names[name:names.find(b'\0',name)].decode()]=dict(value=value,size=size,section=index)
  return sections,symbols,headers

binary=T/'lift-host-thor-light-gnm'
sections,syms,headers=elf(binary)
obj=T/'sw_trampoline.o';osections,osyms,_=elf(obj)
with obj.open('rb') as f:
 sh=osections['.text'];call=osyms['_recomp_call_shim']['value'];f.seek(sh[4]+call);word=struct.unpack('<I',f.read(4))[0]
assert word&0xfc000000==0x14000000
imm=word&0x3ffffff
if imm&(1<<25):imm-=1<<26
objstart=call+imm*4
scalar_start=syms['_recomp_call_shim']['value']+imm*4
ranges=dict(full_bridge=[syms['_recomp_call_shim']['value'],syms['_recomp_dispatch_external']['value']],
            scalar_bridge=[scalar_start,scalar_start+sh[5]-objstart])
rows=[];before=None;f0=None
for name,label in [('t2021-f0','F0'),('t2021-f1a','F1a'),('t2049-f1','F1'),('t2087-thor-off','1.6 OFF'),('t2087-thor-on','1.6 ON')]:
 j=json.loads((R/'out'/name/'results.json').read_text());fps=j['summary']['submitflip_s']
 if f0 is None:f0=fps['mean']
 rows.append(dict(phase=label,mean_submitflip_s=fps['mean'],sd=fps['sd'],cv_percent=fps['cv_percent'],
                  delta_F0_percent=100*(fps['mean']/f0-1),delta_previous_percent=None if before is None else 100*(fps['mean']/before-1),
                  main_cpu_ms_flip=j['summary']['cpu_ms_frame']['main']['mean'],
                  draw_cpu_ms_flip=j['summary']['cpu_ms_frame']['draw-submit']['mean']))
 before=fps['mean']
with (O/'thor-table.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
profiles={};transforms={}
pagesize=json.loads((T/'device-pagesize.json').read_text())['bytes']
for setting in ['off','on']:
 p=R/'out'/('t2087-thor-'+setting);j=json.loads((p/'results.json').read_text())
 ids={v['role']:int(k) for k,v in j['identity'].items() if v['role'] in ['main','draw-submit']}
 sample=[]
 for line in (p/'perf-addresses.txt').read_text().splitlines():
  m=re.match(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+(0x[0-9a-f]+)\s+(.*)',line)
  if m:sample.append(dict(period=int(m[1]),samples=int(m[2]),tid=int(m[3]),pc=int(m[4],16),symbol=m[5]))
 duration=float(re.search(r'Recorded for ([0-9.]+) seconds',(p/'perf.stderr').read_text())[1])
 lost=int(re.search(r'Samples lost: (\d+)',(p/'perf.stderr').read_text())[1]);assert lost==0
 profiles[setting]=dict(sampled_seconds=duration,lost=lost,roles={})
 for role,tid in ids.items():
  xs=[x for x in sample if x['tid']==tid];total=sum(x['period'] for x in xs);groups={}
  for group,bounds in ranges.items():
   matched=[x for x in xs if bounds[0]<=x['pc']<bounds[1]]
   period=sum(x['period'] for x in matched)
   groups[group]=dict(samples=sum(x['samples'] for x in matched),cpu_percent_thread=100*period/total,
                      sampled_cpu_ms_flip=period/1e6/duration/j['summary']['submitflip_s']['mean'])
  matched=[x for x in xs if x['symbol'] in ['lift_hle_try_enter_scalar','lift_hle_leave_scalar']]
  period=sum(x['period'] for x in matched)
  groups['scalar_hooks']=dict(samples=sum(x['samples'] for x in matched),cpu_percent_thread=100*period/total,
                             sampled_cpu_ms_flip=period/1e6/duration/j['summary']['submitflip_s']['mean'])
  profiles[setting]['roles'][role]=dict(tid=tid,total_samples=sum(x['samples'] for x in xs),groups=groups)
 snapshots=[json.loads(l) for l in (p/'snapshots.jsonl').read_text().splitlines()]
 rss=[];tset=set()
 for snap in snapshots:
  tset.add(snap['witness']['transform_hex'])
  main=next(part for part in snap['threads'].split('TID ')[1:] if int(part.splitlines()[0])==snap['witness']['pid'])
  fields=main.splitlines()[1].rsplit(')',1)[1].split();rss.append(int(fields[21])*pagesize/1048576)
 assert len(tset)==1
 transforms[setting]=next(iter(tset))
 profiles[setting]['process_rss_MiB']=dict(min=min(rss),max=max(rss),mean=statistics.mean(rss))
assert transforms['off']==transforms['on']
assert profiles['on']['roles']['draw-submit']['groups']['scalar_hooks']['samples']>0
assert profiles['off']['roles']['draw-submit']['groups']['scalar_hooks']['samples']==0
report=dict(status='PASS_THOR2_PAIRED_CPU_ONLY',rows=rows,profiles=profiles,ranges=ranges,identical_transform_hex=transforms['off'],
            result='Small descriptive gain with overlapping window dispersion; retain opt-in, no demonstrated material throughput improvement.',
            limits=['Sequential OFF then ON, 3x60s each after 30s stabilization; not an interleaved or randomized trial.',
                    'Scalar bridge region includes its selector, which also runs with the option OFF. Hook PCs prove ON admission.',
                    'Bridge self regions exclude callees; shared context accessor cost cannot all be charged to GNM.',
                    'OFF/ON changes dispatcher admission and bookkeeping as well as vector spills; do not attribute total delta or prior 5.19% to SIMD saving.',
                    'RSS snapshots include restoration/stabilization and differ between arms; this is not a controlled memory-cost or leak attribution.',
                    'Retired TLS call counters remain unavailable/null; no zero-call claim. Thor is CPU evidence, not Switch performance.'])
(O/'thor-summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
