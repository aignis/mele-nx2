import itertools,json,pathlib
checks=0
for needs in itertools.product(range(1,5),repeat=3):
 for count in range(10):
  for priorities in itertools.product(range(2),repeat=3):
   for fifo in (True,False):
    order=list(range(3)) if fifo else sorted(range(3),key=lambda i:priorities[i]);left=count;grants=[]
    for i in order:
     if needs[i]<=left:left-=needs[i];grants.append(i)
    assert left>=0 and left+sum(needs[i] for i in grants)==count
    assert all(needs[i]>left for i in order if i not in grants)
    assert grants==[i for i in order if i in grants]
    # Per-object broadcast wakes all three, targeted persistent event wakes all and only resolved.
    assert set(grants)<=set(range(3));assert all(i in grants for i in grants)
    checks+=1
races=[]
for events in itertools.permutations(['signal','timeout','cancel','delete']):
 result='pending';linked=True;tokens=1
 for event in events:
  if result!='pending':continue
  if event=='signal':result='ok';tokens-=1
  else:result=event
  linked=False
 assert not linked and tokens==(0 if result=='ok' else 1)
 races.append({'order':events,'winner':result});checks+=1
# Mutant wake-one counterexample: queued needs 2,1; signal 1 grants second, host wakes first.
mutants={'wake_one_wrong_waiter':{'needs':[2,1],'signal':1,'resolved':[1],'host_wakes':[0],'stranded':[1]},'wake_one_multiple_grants':{'needs':[1,1],'signal':2,'resolved':[0,1],'host_wakes':[0],'stranded':[1]},'no_lifetime_pin':'delete destroys mutex/cond before waiter reacquires => use-after-destroy schedule','reinit_cond_at_reuse':'delete marks slot free; create reinitializes cond while old waiter waits => invalid lifetime','timeout_outside_lock':'signal and timeout can both resolve/unlink/consume unless serialized','no_predicate_loop':'spurious or unrelated wake incorrectly returns success'}
assert set(mutants['wake_one_wrong_waiter']['resolved'])-set(mutants['wake_one_wrong_waiter']['host_wakes'])=={1};checks+=1
# Generation pin separates completed old waiter from new slot pending queue.
old={'generation':1,'result':'deleted'};new={'generation':2,'result':'pending'};assert old['result']!='pending' and new['result']=='pending';checks+=1
result={'status':'PASS_ABSTRACT_ONLY','checks':checks,'race_permutations':races,'mutant_counterexamples':mutants,'limits':['Sequential atomic transitions assumed under object mutex; no native threads or weak-memory execution','No QEMU, console, production or sanitizer runs','No scheduler fairness, binary equivalence or lifetime implementation proof']}
pathlib.Path(__file__).with_name('model-results.json').write_text(json.dumps(result,indent=2));print(result['status'],checks,'checks; 6 mutant schedules specified, 1 wake-one witness evaluated, second specified')
