import unittest
from protocol import Lines,Progress
class Tests(unittest.TestCase):
 def test_stale_and_split(self):
  l=Lines();w=Progress(0)
  self.assertEqual(l.feed('E2_PROGRESS mono_ns=1 blocks=12 flip'),'')
  w.feed(l.feed('s=3 fast=0\n'),1);self.assertEqual((w.blocks,w.flips),(12,3))
  for t in range(2,122):w.feed(l.feed(''),t)
  self.assertTrue(w.stalled(121))
 def test_samples_are_not_guest_progress(self):
  w=Progress(0);w.feed('HOST_SAMPLE n=120\nT84_ROLE tid=1 cpu=0\n',119);self.assertTrue(w.stalled(120))
 def test_real_progress_resets(self):
  w=Progress(0);w.feed('E2_PROGRESS blocks=12 flips=3',119);self.assertFalse(w.stalled(120));self.assertTrue(w.stalled(239))
if __name__=='__main__':unittest.main()
