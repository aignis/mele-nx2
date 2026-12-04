import unittest
from analyze import trace_counts,symbol_coverage
class TraceMapping(unittest.TestCase):
 def test_target_pc_aliases_and_bounds(self):
  pcs=trace_counts(['Trace 0: 0x7fff9999 [81009331/00000000004007f0/00000001/00000200] tree', 'Trace 0: 0x4007f0 [81009331/0000000000900000/00000001/00000200] other', 'Linking TBs 0x4007f0'])
  counts,unknown=symbol_coverage([(0x4007f0,32,'tree'),(0x4007f0,32,'tree_alias'),(0x400810,4,'not_reached')],pcs)
  self.assertEqual(pcs,{0x4007f0:1,0x900000:1})
  self.assertEqual(counts,{'tree':1,'tree_alias':1});self.assertEqual(unknown,1)
  counts,unknown=symbol_coverage([(0x4007f0,32,'tree')],{0x400810:1})
  self.assertEqual(counts,{});self.assertEqual(unknown,1)
if __name__=='__main__':unittest.main()
