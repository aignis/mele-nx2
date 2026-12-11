from pathlib import Path
import sys,copy,struct,importlib.util,unittest
W=Path(__file__).resolve().parents[2]
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=load('old',W/'scripts/t2450/monitor.py');new=load('new',Path(__file__).with_name('monitor.py'));patch=load('patch',Path(__file__).with_name('patch.py'))
fixture=load('fixture',W/'scripts/t2450/test.py').fixture
class Tests(unittest.TestCase):
 def data(self):
  rows=fixture()
  for i,r in enumerate(rows):
   x=389 if i in (0,1,2,3) else 0
   r['witness']['transform_hex']=struct.pack('<ffffff',x+(0.208 if i==1 else 0),0,0,0,0,0).hex()
  b=dict(boundary='before-arm',sampler_armed=False,host_monotonic=-2,capture_end=-1.5,arm_request=-1.4,witness=copy.deepcopy(rows[0]['witness']),counters=dict(vo_flips=0))
  b['witness']['transform_hex']=struct.pack('<ffffff',0,0,0,0,0,0).hex()
  return rows,b
 def test_omitted_onset(self):
  r,b=self.data()
  with self.assertRaisesRegex(ValueError,'no displacement'):old.validate(r)
  self.assertEqual(new.validate(r,b)['status'],'PASS_ACTIVE_ROUTE')
 def test_no_relaxation(self):
  for case in ['stationary','missing','armed','stale','identity','chronology','drift','input','progress']:
   with self.subTest(case=case):
    r,b=self.data()
    if case=='stationary':b['witness']=copy.deepcopy(r[0]['witness'])
    if case=='missing':b['boundary']='initial-proof-only'
    if case=='armed':b['sampler_armed']=True
    if case=='stale':b['arm_request']=0
    if case=='identity':b['witness']['pawn']='0x99'
    if case=='chronology':b['counters']['vo_flips']=100
    if case=='drift':r[3]['witness']['transform_hex']=struct.pack('<ffffff',1000,0,0,0,0,0).hex()
    if case=='input':r[0]['pad']['lx']=128
    if case=='progress':r[1]['counters']['vo_flips']=1
    with self.assertRaises(ValueError):new.validate(r,b)
 def test_patch(self):
  s=(W/'scripts/t2453/monitor.py').read_text();p=patch.patch(s,Path('V:/masseffect/me1-sw2/out/t2462/monitor.py'))
  compile(p,'observer','exec');self.assertLess(p.index('movement-boundary.json'),p.index("shell('touch '+remote+'/t2453.arm')"))
if __name__=='__main__':unittest.main()
