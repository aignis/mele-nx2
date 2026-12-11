"""Describe sampled waits/flip progress; do not infer lock ownership or blocked duration."""
from pathlib import Path
import json,sys,collections
O=Path(sys.argv[1]);path=O/'wait-capture.tsv';lines=[x for x in path.read_text().splitlines() if x.strip()];assert lines[0].startswith('begin_ns');states={};addrs={};pcs={};n=0;transitions=0;prev=None;spans=[]
for line in lines[1:]:
 x=line.split('\t');assert len(x)==8
 t0,flip,tid=int(x[0]),int(x[1]),int(x[2]);after,t1=int(x[6]),int(x[7]);assert t1>=t0 and after>=flip
 if prev is not None:assert flip>=prev;transitions+=flip>prev
 prev=after;n+=1;spans.append(t1-t0);state=x[5].rsplit(')',1)[1].split()[0];states.setdefault(tid,collections.Counter())[state]+=1
 fields=x[3].split()
 if fields and fields[0]=='98' and len(fields)>=9:
  addrs.setdefault(tid,collections.Counter())[fields[1]]+=1;pcs.setdefault(tid,collections.Counter())[fields[-1]]+=1
report=dict(rows=n,read_span_max_us=max(spans)/1000,observed_flip_progress_intervals=transitions,states=states,futex_addresses=addrs,syscall_pcs=pcs,direction='UNKNOWN',reason='Sequential sampled syscall/state and SubmitFlip observations lack validated object ownership and wait/wakeup edges; no causal frame dependency or duration blocked is established.')
(O/'wait-report.json').write_text(json.dumps(report,indent=2)+'\n');print('WAIT_CAPTURE_DESCRIBED',n,'rows; direction UNKNOWN')
