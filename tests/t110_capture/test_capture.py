import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t84_qemu'))
from capture import coverage,budget,commands
from protocol import Progress

def log(n):
 return ('T110_NATIVE_THREADS_BEGIN\n'+''.join(f'  {i} Thread 5.{100+i} (CPU) frame\n' for i in range(1,n+1))+
 'T110_NATIVE_STACKS_BEGIN\n'+''.join(f'Thread {i} (Thread 5.{100+i}):\n#0 fn ()\n#1 parent ()\n' for i in range(1,n+1))+
 'T110_NATIVE_STACKS_COMPLETE\nT84_STACK_CAPTURE_COMPLETE\nT110_GDB_DETACHED\n')
class Tests(unittest.TestCase):
 def test_large_live_set(self):
  for n in [1,27,33,64]:
   d=coverage(log(n));self.assertTrue(d['complete']);self.assertEqual(len(d['captured_threads']),n)
 def test_original_partial_rejected(self):
  p=Path('/home/icasula/e1-t100-qemu-five-seeds-recovered-20261125/101/stacks.log')
  self.assertFalse(coverage(p.read_text())['complete'])
 def test_omitted_thread_rejected(self):
  self.assertFalse(coverage(log(27).replace('#0 fn ()','not a frame',1))['complete'])
 def test_missing_marker_rejected(self):
  for marker in ['T110_NATIVE_STACKS_COMPLETE','T84_STACK_CAPTURE_COMPLETE','T110_GDB_DETACHED']:
   self.assertFalse(coverage(log(27).replace(marker,''))['complete'])
 def test_empty_or_truncated_rejected(self):
  self.assertFalse(coverage('')['complete']);self.assertFalse(coverage(log(27)[:100])['complete'])
 def test_budget_scales_separately_from_watchdog(self):
  self.assertEqual(budget(27),270);self.assertEqual(budget(1),120);self.assertEqual(budget(1000),600)
  w=Progress(0);self.assertFalse(w.stalled(119.999));self.assertTrue(w.stalled(120))
 def test_no_full_locals_no_python(self):
  text=' '.join(commands('fibers.gdb'));self.assertIn('bt 48',text);self.assertNotIn('bt full',text);self.assertNotIn('python',text)
if __name__=='__main__':unittest.main()
