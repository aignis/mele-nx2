import copy,struct,unittest
from monitor import validate,PHASES
def fixture():
 rows=[]
 for i,p in enumerate(PHASES):
  for j in range(2):
   rows.append(dict(phase=p,host_monotonic=i*3+j,counters=dict(vo_flips=i*3+j+1),pad=dict(lx=0 if i==0 else 255 if i==2 else 128,buttons=0,returned_buffer_verified=True,successful_reads=1),witness=dict(status='PASS_TYPED_RESTORATION',logical_map='MapNOR01',property_metadata_checked=True,world='0x1',controller='0x2',pawn='0x3',transform_hex=struct.pack('<ffffff',j*2 if i%2==0 else 0,0,0,0,0,0).hex())))
 return rows
class Tests(unittest.TestCase):
 def test_valid(self): self.assertEqual(validate(fixture())['status'],'PASS_ACTIVE_ROUTE')
 def test_rejections(self):
  for kind in ('stationary','drift','identity','delivery','reads','frames','nan','order','missing'):
   with self.subTest(kind=kind):
    r=fixture()
    if kind=='stationary':r[1]['witness']['transform_hex']=r[0]['witness']['transform_hex']
    if kind=='drift':r[3]['witness']['transform_hex']=struct.pack('<ffffff',10,0,0,0,0,0).hex()
    if kind=='identity':r[1]['witness']['pawn']='0x4'
    if kind=='delivery':r[1]['pad']['returned_buffer_verified']=False
    if kind=='reads':r[0]['pad']['successful_reads']=r[1]['pad']['successful_reads']=0
    if kind=='frames':r[1]['counters']['vo_flips']=1
    if kind=='nan':r[1]['witness']['transform_hex']=struct.pack('<ffffff',float('nan'),0,0,0,0,0).hex()
    if kind=='order':r.reverse()
    if kind=='missing':r.pop()
    with self.assertRaises(ValueError):validate(r)
if __name__=='__main__':unittest.main()
