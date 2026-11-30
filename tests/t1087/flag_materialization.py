"""Optional NZCV dead materialization. PF/AF stores and all accesses stay intact.
Only local boolean assignments are removed; no store, access or barrier moves.
Unknown operations, aliases, calls, reentry and exits observe all six flags.
The emitter's already-audited TLS context lookup has no callbacks, flag reads,
or side effects (guest_context.S ABI v2); PF/AF remain eager byte stores.
"""
import re
from region import FLAGS, SUPPORTED, COND
NZCV=frozenset('NZCV')
def observation(item):
 i=item['instruction']
 return (i['Op'] not in SUPPORTED or i['Op'] in ['PUSH','POP','RET']
  or any(a['Kind']=='mem' for a in (i['Args'] or []))
  or any(item.get(k,False) for k in ['helper','aliasing','reentry','observable']))
def policy(plan):
 items={x['instruction']['PC']:x for x in plan['instructions']}
 live={p:set() for p in items};after={p:set() for p in items}
 changed=True
 while changed:
  changed=False
  for p,x in reversed(list(items.items())):
   successors=x['successors']
   out=set().union(*(live[t] if t in live else set(FLAGS) for t in successors)) if successors else set(FLAGS)
   # Observe both sides of a potential callback, alias or reentry point;
   # without an ordering proof its own definitions may also be exposed.
   if observation(x):out.update(FLAGS)
   # Partial definitions never kill flags they may preserve.
   f=x['flags'];incoming=set(f['uses'])|(out-set(f['must_define']))
   if observation(x):incoming.update(FLAGS)
   if after[p]!=out or live[p]!=incoming:after[p]=out;live[p]=incoming;changed=True
 return {p:dict(live_in=sorted(live[p]),live_out=sorted(after[p]),observation=bool(observation(x)),omit=sorted((set(x['flags']['defines'])&NZCV)-after[p])) for p,x in items.items()}
def prune(code,plan):
 pol=policy(plan);parts=re.split(r'(L_([0-9a-f]+):; COVER\(\d+\);[^\n]*\n)',code)
 for k in range(1,len(parts),3):
  pc=int(parts[k+1],16);omit=set(pol[pc]['omit'])
  item=next(x for x in plan['instructions'] if x['instruction']['PC']==pc)
  # SHL computes V from the new N inside the same instruction. Retain that
  # local dependency even when the outgoing N itself is dead.
  if item['instruction']['Op']=='SHL' and item['flags']['kind']=='shift' and 'V' not in omit:omit.discard('N')
  if item['flags'].get('carry_flip') and 'C' in COND.get(item['flags'].get('branch_condition'),set()):omit.discard('C')
  if not omit:continue
  text=parts[k+2]
  # All emitted NZCV assignments are scalar expressions without semicolons.
  # Expand the sole chain first; each dead bit is then independently omitted.
  text=re.sub(r'\bc=v=([^;]+);',r'c=\1;v=\1;',text)
  text=re.sub(r'\b([nzcv])=(?!=)([^;{}]+);',lambda m:'' if m[1].upper() in omit else m[0],text)
  parts[k+2]=text
 # Captured PCs are metadata, not source text.
 return ''.join(v for k,v in enumerate(parts) if k%3!=2)
