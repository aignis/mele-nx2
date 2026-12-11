"""Original T3157 exporter rows; preserve upstream reader and add report totals."""
import importlib.util,json,hashlib
from pathlib import Path
p=Path(__file__).parents[1]/'t3157/read.py';s=importlib.util.spec_from_file_location('exporter',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def read(path):
 path=Path(path);d=json.loads(path.read_text());r=m.analyze(d);tickets={}
 for op in d['opcodes']:
  t=tickets.setdefault(op['ticket'],dict(ticket=op['ticket'],ticks=0,wall_ns=0,packets=0,draw_calls=0,emitted_calls=0,omitted_calls=0,command_capacity=0))
  for k in ('ticks','wall_ns'):t[k]+=sum(b[k] for b in op['scope'])
  for k in ('packets','draw_calls','emitted_calls','omitted_calls','command_capacity'):t[k]+=op[k]
  identities=[i for i in d['identities'] if (i['ticket'],i['route'],i['opcode'])==(op['ticket'],op['route'],op['opcode'])]
  if r['status']=='COMPLETE':
   assert sum(i['draw']==0 for i in identities)==op['packets'],'opcode packet identity count'
   draws=[i for i in identities if i['draw']]
   assert len(draws)==op['draw_calls'],'opcode draw identity count'
   assert sum(bool(i['emitted']) for i in draws)==op['emitted_calls'],'opcode emitted count'
   assert sum(not i['emitted'] for i in draws)==op['omitted_calls'],'opcode omitted count'
 raw={k:sum(b[k] for b in d['scope']) for k in ('ticks','wall_ns')}
 unattributed={k:sum(b[k] for b in d['unattributed_scope']) for k in ('ticks','wall_ns')}
 if r['status']=='COMPLETE':
  assert all(sum(t[k] for t in tickets.values())+unattributed[k]==raw[k] for k in raw),'exclusive ticket/global mismatch'
 return dict(file=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),eligible=r['status']=='COMPLETE',observed=r,tickets=sorted(tickets.values(),key=lambda t:t['ticket']),total=raw,measured_delta=dict(ticks=d['last_ticks']-d['first_ticks'],wall_ns=d['last_wall_ns']-d['first_wall_ns']),unattributed=unattributed,limits='CP raw ticks; wall_ns nanoseconds. Exclusive sums, no overhead subtraction. Command capacity is not GPU draw count.')
def run(path):
 p=Path(path);files=[p] if p.is_file() else sorted(p.rglob('*.breakdown.json'))
 if not files:raise ValueError('breakdown absent; not zero CPU')
 reports=[read(f) for f in files]
 return dict(eligible=all(r['eligible'] for r in reports),captures=reports)
