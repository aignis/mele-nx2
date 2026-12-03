import sys
from collect import PCS, validate, reduce_hit

def run():
 rows=[dict(duration=5,hits=1000,point=next(iter(PCS)),inherit=0,event_per_tid=True) for _ in range(9)]
 assert validate(rows)
 try: validate(rows[:8]); raise AssertionError('window count')
 except AssertionError: pass
 bad=[dict(x) for x in rows];bad[0]['hits']=1001
 try: validate(bad); raise AssertionError('hit cap')
 except AssertionError: pass
 h={'slot':2,'tid':7,'time':12}
 assert reduce_hit(h,{2:{'generation':4}},{2:{'generation':4}},[{'tid':7,'start':10,'end':20}])['association']=='slot'
 assert reduce_hit(h,{2:{'generation':4}},{2:{'generation':5}},[{'tid':7,'start':10}])['reason']=='generation_changed'
 assert reduce_hit(h,{2:{'generation':4}},{2:{'generation':4}},[{'tid':7,'start':10},{'tid':7,'start':11}])['reason']=='tid_lifetime_ambiguous'
 print('PASS synthetic decoder/reducer; 9 windows, 5s, 1000 hits caps; generation and ambiguous-TID cuts')
run()
