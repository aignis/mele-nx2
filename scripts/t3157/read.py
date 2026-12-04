from pathlib import Path
import json,sys
NAMES=['gap','rest','packet_exclusive','draw_exclusive','OnSubmit','Flush','instrumentation','pipeline','state','textures','upload','detile','queue_flush','scheduler_wait','wait_reg_mem','driver','range_preparation']
def analyze(d):
 names=NAMES[:16] if d['schema']==1 else NAMES if d['schema']==2 else []
 if not names or len(d['scope'])!=len(names):raise ValueError('schema/scope mismatch')
 def u(v):return type(v) is int and 0<=v<=2**64-1
 for key in ['generation','frequency_hz','handle','first_ticks','last_ticks','first_wall_ns','last_wall_ns']:
  if not u(d[key]):raise ValueError('noninteger/invalid clock counter')
 for table in [d['scope'],d['unattributed_scope']]+[r['scope'] for r in d['opcodes']]:
  if len(table)!=len(names) or any(not u(b[k]) for b in table for k in ['ticks','wall_ns','intervals','calls']):raise ValueError('invalid bin')
 complete=d['complete'] and not any(d[k] for k in ['invalid','overflow','cut','loss'])
 if d['complete'] and not complete:raise ValueError('contradictory complete flag')
 if complete:
  if sum(x['ticks'] for x in d['scope'])!=d['last_ticks']-d['first_ticks']:raise ValueError('CPU reconciliation')
  if sum(x['wall_ns'] for x in d['scope'])!=d['last_wall_ns']-d['first_wall_ns']:raise ValueError('wall reconciliation')
  if not d['handle'] or not d['frequency_hz']:raise ValueError('invalid clock identity')
 if complete and any(row['result'] for row in d['driver_results']):raise ValueError('driver error')
 keys=set();packets={};draws=set()
 for row in d['opcodes']:
  key=(row['ticket'],row['route'],row['opcode'])
  if key in keys or len(row['scope'])!=len(names):raise ValueError('duplicate/invalid opcode')
  keys.add(key)
  if not row['ticket'] or not all(u(row[k]) for k in ['ticket','route','opcode','packets','draw_calls','emitted_calls','omitted_calls','command_capacity','suspensions','suspended_wall_ns']) or row['route']>=4 or row['opcode']>=258:raise ValueError('invalid opcode identity/counter')
  if complete and row['emitted_calls']+row['omitted_calls']!=row['draw_calls']:raise ValueError('draw coverage')
 for row in d['identities']:
  if not u(row['packet']) or not row['packet'] or not u(row['draw']) or not u(row['ticket']) or not row['ticket']:raise ValueError('invalid packet/draw ID')
  if not row['draw']:
   if row['packet'] in packets:raise ValueError('duplicate packet ID')
   packets[row['packet']]=(row['ticket'],row['route'],row['opcode'])
 for row in d['identities']:
  if row['draw']:
   if row['draw'] in draws:raise ValueError('duplicate draw ID')
   draws.add(row['draw'])
   if packets.get(row['packet'])!=(row['ticket'],row['route'],row['opcode']):raise ValueError('orphan draw')
   if complete and not row['resolved']:raise ValueError('unresolved draw')
 if complete and (len(packets)!=sum(r['packets'] for r in d['opcodes']) or len(draws)!=sum(r['draw_calls'] for r in d['opcodes'])):raise ValueError('identity coverage')
 if complete and len({row['ticket'] for row in d['opcodes']})!=3:raise ValueError('three selected tickets required')
 for k in range(len(names)):
  for metric in ['ticks','wall_ns','intervals','calls']:
   subtotal=sum(r['scope'][k][metric] for r in d['opcodes'])
   if subtotal>d['scope'][k][metric]:raise ValueError('duplicate attribution')
   if complete and subtotal+d['unattributed_scope'][k][metric]!=d['scope'][k][metric]:raise ValueError('opcode reconciliation')
 return dict(status='COMPLETE' if complete else 'INCOMPLETE',generation=d['generation'],frequency_hz=d['frequency_hz'],handle=d['handle'],scopes={name:value for name,value in zip(names,d['scope'])},opcodes=d['opcodes'],foreign_threads=d['foreign_threads'],errors={k:d[k] for k in ['invalid','overflow','cut','loss']},limits=d['limits'])
def run(directory):
 files=sorted(Path(directory).rglob('*.breakdown.json'))
 if not files:raise ValueError('breakdown absent; not zero CPU')
 return [dict(file=str(p),**analyze(json.loads(p.read_text()))) for p in files]
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('read.py RUN OUTPUT.json')
 data=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(data,indent=2)+'\n');print([r['status'] for r in data])
