import hashlib,json,unittest
from pathlib import Path
from analyze import evaluate,ratio_summary,ratios
class AnalysisTests(unittest.TestCase):
 def records(self,ratio):
  a=dict(measurement='main_thread_cpu_exact_boundary_v1',identity_verified=True,acquisition_evidence=['fixture'],policy_sha256='same',protocol_sha256=hashlib.sha256(Path(__file__).with_name('protocol.json').read_bytes()).hexdigest(),runs=[dict(cpu_seconds=1.,functional=True) for _ in range(8)])
  b={**a,'runs':[],'calibration_sha256':hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()}
  for order in ['AB','BA']*4:
   pair=[dict(cpu_seconds=1.,functional=True),dict(cpu_seconds=ratio,functional=True)]
   b['runs'].extend(pair if order=='AB' else pair[::-1])
  return a,b
 def test_direction_and_gain(self):
  a,b=self.records(.8);x=evaluate(a,b);self.assertTrue(x['native_selected']);self.assertAlmostEqual(x['candidate']['geometric_mean'],.8)
 def test_below_threshold(self):
  a,b=self.records(.9);self.assertFalse(evaluate(a,b)['native_selected'])
 def test_incomplete(self):
  a,b=self.records(.8);a['runs'][6]['cpu_seconds']=None;b['calibration_sha256']=hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()
  self.assertFalse(evaluate(a,b)['native_selected']);self.assertIsNone(ratio_summary([1.,1.,1.,None],4)['noise'])
 def test_functional_failure(self):
  a,b=self.records(.8);b['runs'][0]['functional']=False;self.assertFalse(evaluate(a,b)['native_selected'])
 def test_wrong_calibration(self):
  a,b=self.records(.8);b['calibration_sha256']='changed'
  with self.assertRaises(AssertionError):evaluate(a,b)
 def test_noise(self):
  x=ratio_summary([1.02,1/1.02,1.02,1/1.02],4)
  self.assertGreaterEqual(x['threshold'],.15);self.assertGreaterEqual(x['threshold'],3*x['noise'])
if __name__=='__main__':unittest.main()
