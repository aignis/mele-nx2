import copy,json,unittest
from pathlib import Path
from analyze import analyze
C=json.loads((Path(__file__).resolve().parents[2]/'metadata/t2230/contract.json').read_text())
def fixture():
 return dict(status=[2,1,64,16384,2,0,0,2,2,0,1],cursor=2,arm=True,stop=True,persistence_verified=True,window=dict(start_ns=0,end_ns=100,required_ns=100),threads=[dict(tid=7,generation=1,start_ns=0,end_ns=100)],objects=[dict(object=9,generation=1,start_ns=0,end_ns=100)],records=[[1,10,7,5,1,1,9,0],[2,20,7,6,1,1,9,0]])
class Tests(unittest.TestCase):
 def test_complete(self):
  r=analyze(fixture(),C);self.assertEqual(r['status'],'COMPLETE');self.assertEqual(r['spans'][0]['elapsed_ns'],10);self.assertIsNone(r['spans'][0]['blocked_ns'])
 def test_mixed(self):
  d=fixture();d['records'] += [[3,21,7,128,42,3,9,0],[4,25,7,129,42,3,9,0]]
  d['status'][4]=d['status'][7]=d['status'][8]=d['cursor']=4
  r=analyze(d,C);self.assertEqual(r['status'],'COMPLETE');self.assertEqual(len(r['runtime_wait_spans']),1);self.assertEqual(len(r['groups']),1)
 def test_incoherent(self):
  d=fixture();d['status'][6]=1;self.assertEqual(analyze(d,C)['status'],'INCOMPLETE')
  d=fixture();d['status_history']=[dict(phase='sealed',status=d['status']),dict(phase='armed',status=d['status'])];self.assertEqual(analyze(d,C)['status'],'INCOMPLETE')
 def test_runtime_contract(self):
  import analyze as module
  rt=json.loads((Path(module.__file__).resolve().parents[2]/'scripts/t2221/receipt.json').read_text())
  for code in rt['kind_codes'].values():
   d=fixture();d['records'][1][3]=code;self.assertEqual(analyze(d,C)['status'],'COMPLETE')
  for code in (25,127,148,999):
   d=fixture();d['records'][1][3]=code;self.assertEqual(analyze(d,C)['status'],'INCOMPLETE')
 def test_lifecycle_reuse(self):
  d=fixture()
  extra=[(136,70,1,9,0),(146,70,1,9,123),(138,70,1,9,0),(145,70,1,9,900),(144,70,1,9,2**64-1),(144,70,1,9,0),(143,70,1,9,0),(136,71,2,9,0),(146,71,2,9,456),(147,0,0,0,19200000),(136,70,1,9,0),(143,70,1,9,0)]
  for code,tid,gen,obj,val in extra:
   serial=len(d['records'])+1;d['records'].append([serial,serial+20,7,code,tid,gen,obj,val])
  n=len(d['records']);d['status'][4]=d['status'][7]=d['status'][8]=d['cursor']=n
  r=analyze(d,C);self.assertEqual(r['status'],'COMPLETE');a,b=r['native_lifetimes'];self.assertTrue(a['retirement_observed']);self.assertFalse(b['retirement_observed']);self.assertEqual(a['final_ticks'][0]['ticks'],900);self.assertEqual(a['close_results'][0]['result'],-1);self.assertEqual(b['entry'],456)
  self.assertEqual(next(x for x in r['runtime_events'] if x['kind']=='CPU_FREQUENCY')['tick_frequency_hz'],19200000)
 def test_failed_close_does_not_retire(self):
  d=fixture();d['records'][0][3:]=[144,70,1,9,2**64-1];d['records'][1][3:]=[145,70,1,9,99]
  r=analyze(d,C);self.assertEqual(r['status'],'COMPLETE');self.assertFalse(r['native_lifetimes'][0]['retirement_observed']);self.assertEqual(r['native_lifetimes'][0]['close_results'][0]['result'],-1)
 def test_loss(self):
  d=fixture();d['status'][4]=3;d['status'][5]=1;self.assertEqual(analyze(d,C)['status'],'INCOMPLETE')
 def test_reuse(self):
  d=fixture();d['threads']=[dict(tid=7,generation=1,start_ns=0,end_ns=15),dict(tid=7,generation=2,start_ns=15,end_ns=100)]
  r=analyze(d,C);self.assertEqual(len(r['spans']),0);self.assertEqual(len(r['gaps']),2);self.assertEqual(len(r['groups']),2)
 def test_unpaired(self):
  d=fixture();d['records'][1][3]=4;r=analyze(d,C);self.assertEqual(len(r['spans']),0);self.assertEqual(r['observed_edges'][0]['causal_wakeup'],'no medido');self.assertTrue(r['gaps'])
 def test_abi1(self):
  d=fixture();d['status']=d['status'][:7];self.assertEqual(analyze(d,C)['status'],'INCOMPLETE')
 def test_serial_cursor(self):
  for field in ('serial','cursor','seal','persistence','duration','unarmed','unknown'):
   d=fixture()
   if field=='serial':d['records'][1][0]=4
   if field=='cursor':d['cursor']=1
   if field=='seal':d['status'][10]=0
   if field=='persistence':d['persistence_verified']=False
   if field=='duration':d['window']['end_ns']=99
   if field=='unarmed':d['arm']=False
   if field=='unknown':d['records'][0][3]=999
   self.assertEqual(analyze(d,C)['status'],'INCOMPLETE',field)
 def test_missing_lifecycle(self):
  d=fixture();d['threads']=[];r=analyze(d,C);self.assertFalse(r['spans']);self.assertTrue(r['gaps'])
if __name__=='__main__':unittest.main()
