"""Executable event contract for E1/T2486; JSONL input, exit 0 accept / 1 reject.
Each invalidation's batch is the last required previous-reader frontier (0=independent).
A ticket authorizes conservative reuse of the borrowed command graph, not GPU resources.
"""
import json,sys

def validate(events):
 errors=[];completed=set();expected={};invalidated=set();flight=False;reads=set();released=set()
 for n,e in enumerate(events):
  k,b,r,v=(e[x] for x in ['kind','batch','resource','value'])
  def fail(why):errors.append(f'{n}:{why} batch={b} resource={r}')
  if k=='expect':expected[b,r]=v
  elif k=='in_flight':flight|=v>=3
  elif k=='ticket':
   if any(x not in completed for x in range(1,b)):fail('non-FIFO ticket')
   if len([pair for pair in reads if pair[0]==b])!=2:fail('ticket before nested reads')
   completed.add(b)
  elif k=='owner_release':
   if b not in completed:fail('early owner release')
   if b in released:fail('duplicate owner release')
   released.add(b)
  elif k=='guest_write':
   if b not in completed:fail('early guest overwrite')
   invalidated.discard(r)
  elif k=='invalidate':
   if b and b not in completed:fail('frontier overtake')
   invalidated.add(r)
  elif k=='read':
   if (b,r) not in expected or v!=expected[b,r]:fail('borrowed bytes changed')
   if r not in invalidated:fail('read before required invalidation')
   reads.add((b,r))
  else:fail('unknown event')
 if not flight:errors.append('missing several batches in flight')
 if completed!={1,2,3,4}:errors.append('missing completion frontier')
 if released!={1,2,3,4}:errors.append('missing owner release')
 return errors

if __name__=='__main__':
 errors=validate([json.loads(s) for s in open(sys.argv[1]) if s.strip()]);print('REJECT' if errors else 'ACCEPT',*errors,sep='\n');raise SystemExit(bool(errors))
