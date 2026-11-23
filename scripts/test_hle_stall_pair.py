"""Synthetic HLE pair controls, including suspended active fibers and unavailable samples."""
import argparse,json,subprocess,sys
from pathlib import Path
from check_hle_stall_pair import compare
from test_stall_pair import BUILD,START,PROGRESS,group

def rows(seq,gen=2,lifetime=1):
 return ''.join(f'HLE_STATE build={BUILD} seq={seq} slot={s} valid=1 busy=0 generation={gen} lifetime={lifetime} identity=0x0 site=0x0 depth=0 route=0 event=1 event_identity=0x0 event_site=0x0 event_depth=0 event_route=0\n' for s in range(-1,48))
def sample(seq,tick,gen=2,lifetime=1):
 g=group(seq,tick,5);pos=g.index('STALL_END ');return g[:pos]+rows(seq,gen,lifetime)+g[pos:]
def run(out):
 out.mkdir(parents=True,exist_ok=False);a=START+PROGRESS+sample(1,100)+PROGRESS;b=a+sample(2,2200)+PROGRESS;results=[]
 def check(name,x,y,status=None):
  (out/(name+'-first.partial')).write_text(x);(out/(name+'-second.partial')).write_text(y)
  try:r=compare(x.encode(),y.encode(),BUILD,'CONTROL-0000')
  except (ValueError,UnicodeError) as e:
   assert status is None,(name,str(e));results.append({'case':name,'rejected':True,'reason':str(e)});return
  assert r['status']==status,(name,r['status']);assert r['executing_slot'] is None
  results.append({'case':name,'status':status});(out/(name+'.json')).write_text(json.dumps(r,indent=2))
 check('stable',a,b,'COMPLETE_HLE_STALL_PAIR')
 check('lifetime-reuse',a,a+sample(2,2200,8,3)+PROGRESS,'COMPLETE_HLE_STALL_PAIR')
 active='identity=0x123 site=0x456 depth=2 route=1 event=3 event_identity=0x123 event_site=0x456 event_depth=2 event_route=1'
 inactive='identity=0x0 site=0x0 depth=0 route=0 event=1 event_identity=0x0 event_site=0x0 event_depth=0 event_route=0'
 # Two active HLEs can coexist in different slots; never label either executing.
 x=a.replace(inactive,active);y=b.replace(inactive,active)
 check('suspended-active-hles',x,y,'COMPLETE_HLE_STALL_PAIR')
 for name,flags in [('busy','valid=0 busy=1'),('unknown','valid=0 busy=0')]:
  y=a+(sample(2,2200).replace('valid=1 busy=0 generation=2 lifetime=1',flags+' generation=0 lifetime=0').replace('event=1','event=0'))+PROGRESS
  check(name,a,y,'HLE_STALL_PAIR_UNKNOWN')
  check(name+'-stale-payload',a,y.replace('generation=0 lifetime=0','generation=0 lifetime=7'))
 tail=b[len(a):]
 line=next(l for l in tail.splitlines(True) if 'HLE_STATE' in l)
 mutations={'missing-slot':tail.replace(line,''),'duplicate-slot':tail.replace(line,line*2),'wrong-build':tail.replace('HLE_STATE build='+BUILD,'HLE_STATE build=wrong'),
 'wrong-sequence':tail.replace('HLE_STATE build='+BUILD+' seq=2','HLE_STATE build='+BUILD+' seq=3'),
 'odd-generation':tail.replace('generation=2','generation=3'),'zero-generation':tail.replace('generation=2','generation=0'),
 'lifetime-regression':tail.replace('lifetime=1','lifetime=0'),'changed-same-generation':tail.replace('lifetime=1','lifetime=2'),
 'flags-conflict':tail.replace('valid=1 busy=0','valid=1 busy=1'),'retired-active':tail.replace(inactive,active.replace('event=3','event=5')),
 'missing-field':tail.replace(' busy=0',''),'invalid-route':tail.replace('route=0','route=7')}
 for name,t in mutations.items():check(name,a,a+t)
 x=START+PROGRESS+sample(1,100,8,3)+PROGRESS
 check('generation-regression',x,x+sample(2,2200,6,3)+PROGRESS)
 check('lifetime-regression-nonzero',x,x+sample(2,2200,10,2)+PROGRESS)
 check('missing-trailer',a,b.replace(f'STALL_END build={BUILD} seq=2 io_ok=1 tick=2202\n',''))
 for name,expected in [('stable',0),('busy',1),('unknown',1),('missing-slot',1)]:
  cmd=[sys.executable,str(Path(__file__).with_name('check_hle_stall_pair.py')),str(out/(name+'-first.partial')),str(out/(name+'-second.partial')),'--build-id',BUILD,'--run-label','CONTROL-0000']
  r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert r.returncode==expected,(name,r.stdout)
  (out/(name+'-cli.txt')).write_bytes(r.stdout);results.append({'case':name+'-cli','expected_exit':expected,'actual_exit':r.returncode})
 (out/'results.json').write_text(json.dumps({'status':'PASS','scope':'synthetic controls; no Horizon or executing slot claim','cases':results},indent=2));print('HLE_PAIR_CONTROLS_PASS',len(results))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out)
