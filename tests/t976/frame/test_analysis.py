import unittest
from analyze import proc,thread_delta,summary
class Accounting(unittest.TestCase):
 def test_proc_spaces(self):
  v=['0']*40;v[11]='12';v[12]='3';v[19]='99';v[36]='5'
  self.assertEqual(proc('123 (name with ) space) '+' '.join(v)),dict(tid=123,name='name with ) space',ticks=15,start=99,cpu=5))
 def test_lifetime_reuse_and_missing(self):
  a=dict(tid=1,start=10,ticks=10);b=dict(tid=1,start=10,ticks=20)
  self.assertEqual(thread_delta(a,b,100),.1)
  self.assertIsNone(thread_delta(a,{**b,'start':11},100));self.assertIsNone(thread_delta(None,b,100))
 def test_decrease_rejected(self):
  with self.assertRaises(ValueError):thread_delta(dict(tid=1,start=1,ticks=2),dict(tid=1,start=1,ticks=1),100)
 def test_pair_order(self):
  s=summary([1,2,2,1,1,2,2,1]);self.assertEqual(s['ratios'],[2,2,2,2]);self.assertFalse(s['stable'])
 def test_incomplete_not_replaced(self):self.assertEqual(summary([1]*7+[None])['status'],'INCOMPLETE')
 def test_equal(self):self.assertTrue(summary([1]*8)['stable'])
if __name__=='__main__':unittest.main()
