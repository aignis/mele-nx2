#!/usr/bin/env python3
"""Unit guards for map ownership, independent of a large existing Switch link."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from t49_switch_link_control import bind,map_ranges,owner_identity,LinkControlError
class OwnershipTests(unittest.TestCase):
 def setUp(self):
  self.cwd='/home/example/build';self.sym={'name':'fn','address':0x1000,'size':8}
  self.rows=[{'kind':'object','path':self.cwd+'/fast.o','sha256':'a'}]
 def ranges(self,body):return map_ranges('Discarded input sections\n .text 0x1000 0x8 discarded.o\nLinker script and memory map\n'+body)
 def test_multiline_and_discarded(self):
  ranges=self.ranges(' .text.fn\n 0x1000 0x10 fast.o\n 0x1000 fn\n');self.assertEqual(len(ranges),1);self.assertEqual(bind(self.sym,ranges,self.rows,self.cwd)[0],self.rows[0])
 def test_inline(self):self.assertEqual(bind(self.sym,self.ranges(' .text.fn 0x1000 0x10 fast.o\n'),self.rows,self.cwd)[0],self.rows[0])
 def test_unknown_object(self):
  with self.assertRaisesRegex(LinkControlError,'UNKNOWN_OR_AMBIGUOUS'):bind(self.sym,self.ranges(' .text.fn 0x1000 0x10 unknown.o\n'),self.rows,self.cwd)
 def test_duplicate_catalog(self):
  with self.assertRaisesRegex(LinkControlError,'UNKNOWN_OR_AMBIGUOUS'):bind(self.sym,self.ranges(' .text.fn 0x1000 0x10 fast.o\n'),self.rows*2,self.cwd)
 def test_ambiguous_provider(self):
  with self.assertRaisesRegex(LinkControlError,'AMBIGUOUS_OR_MISSING'):bind(self.sym,self.ranges(' .text.fn 0x1000 0x10 fast.o\n .text.fn 0x1000 0x10 other.o\n'),self.rows,self.cwd)
 def test_function_crosses_section(self):
  with self.assertRaisesRegex(LinkControlError,'AMBIGUOUS_OR_MISSING'):bind({**self.sym,'size':17},self.ranges(' .text.fn 0x1000 0x10 fast.o\n'),self.rows,self.cwd)
 def test_notype_zero_size_bound(self):
  sym={**self.sym,'size':0,'kind':0};_,bounds=bind(sym,self.ranges(' .text 0x1000 0x10 fast.o\n'),self.rows,self.cwd);self.assertEqual(bounds['end'],0x1010)
 def test_archive_member_identity(self):self.assertEqual(owner_identity('/home/example/lib.a(mem.o)',self.cwd),('member','/home/example/lib.a','mem.o'))
if __name__=='__main__':unittest.main()
