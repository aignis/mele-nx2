from pathlib import Path
import argparse,json,re,hashlib,collections
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();out=a.out
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((out/'receipt.json').read_text());assert r['status']=='PASS_CONTINUOUS_BLOCK_PARITY' and r['candidate_identical_to_T2976']
c=json.loads((out/'cfg.json').read_text());assert sha(out/'cfg.json')==r['cfg_sha256']
graph={int(n['pc'],16):n for n in c['nodes']};assert len(graph)==181
for path,h in r['compiled'].items():assert sha(out/'source'/path)==h,path
summary=[]
for row in r['runs']:
 path=out/row['log'];assert sha(path)==row['sha256'];text=path.read_text();q=1024;hist=collections.Counter();pcs=collections.Counter()
 rows=re.findall(r'^DISPATCH start=([0-9a-f]+) next=([0-9a-f]+) guest=(\d+) remaining=(\d+)$',text,re.M)
 assert len(rows)==r['dispatch_counts'][f"{row['mode']}-{row['hz']}"][-1]['dispatched']
 for start,nextpc,n,left in rows:
  start=int(start,16);n=int(n);left=int(left);assert start in graph
  if row['mode']=='instruction':assert n==1
  else:
   chain=graph[start]['block_if_budget_sufficient'];assert n==(len(chain) if q>=len(chain) else 1),(start,n,chain,q)
  assert 0<n<=q and left==q-n;q=left;hist[n]+=1;pcs[start]+=1
 assert q==866 and sum(n*k for n,k in hist.items())==158
 checks=[line for line in text.splitlines() if line.startswith('CHECK ')];assert len(checks)==6
 counts=r['dispatch_counts'][f"{row['mode']}-{row['hz']}"];assert len(counts)==6
 for check,count in zip(checks,counts):
  consumed=int(re.search(r'consumed=(\d+)',check)[1]);remaining=int(re.search(r'quota=(\d+)',check)[1]);assert consumed==count['guest']==1024-remaining
 summary.append(dict(mode=row['mode'],hz=row['hz'],dispatches=len(rows),guest_instructions=158,quota_remaining=q,grouped_dispatches=sum(k for n,k in hist.items() if n>1),instructions_per_dispatch=dict(sorted(hist.items())),unique_executed_entries=len(pcs),six_boundaries=counts))
for mode in ['instruction','block']:
 x=[s for s in summary if s['mode']==mode];assert len(x)==2 and x[0]['six_boundaries']==x[1]['six_boundaries'] and x[0]['instructions_per_dispatch']==x[1]['instructions_per_dispatch']
assert sha(out/'instruction-trace.txt')==sha(out/'block-trace.txt')
proof=dict(task='T2979',status='PASS_ACTUAL_DISPATCHES_MATCH_GENERATED_CFG',source_receipt_sha256=sha(out/'receipt.json'),nodes=len(graph),observer_entries=c['observer_entries'],summary=summary,limits=['Counters are QEMU instrumentation, not a timing or FPS result.','Counts exclude import resolution and HLE scheduling, and count only actual dispatch_emitted calls.'])
(out/'dispatch-proof.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof))
