import importlib.util
from pathlib import Path
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('summary',ROOT/'scripts/run_memory_summary.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class SummaryTests(unittest.TestCase):
 def test_absent_and_observed_zero(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);text=m.summarize(p,ROOT/'scripts/analyze_sd_logs.py')
   self.assertIn('Pico comprometido HOST_VISIBLE: N/D',text)
   self.assertIn('Devuelto al driver, contador observado: N/D',text)
   (p/'t8-buffer.log').write_text('T196 seq=1 event=memory_sample returned_to_driver=0\n')
   self.assertIn('Devuelto al driver, contador observado: 0.000 MiB (0 B)',m.summarize(p,ROOT/'scripts/analyze_sd_logs.py'))
 def test_cumulative_dedup_origin_and_validity(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);line='T196 build=b run=r seq=1 event=memory_sample returned_to_driver=100 tex_evicted=7 vma_block_bytes=999 vma_block_bytes_valid=0\n'
   (p/'t8-buffer.log').write_text(line+line+'T196 build=b run=r seq=2 event=vkAllocateMemory result=-2 admitted=0\nT196 build=b run=r seq=3 event=vkAllocateMemory result=-2 admitted=1\n')
   rows=m.collect(p);self.assertEqual(len(rows),3)
   self.assertTrue(m.cumulative(rows,'tex_evicted').startswith('7 ['))
   self.assertEqual(m.peak(rows,['vma_block_bytes'],'vma_block_bytes_valid'),'N/D')
   text=m.summarize(p,ROOT/'scripts/analyze_sd_logs.py');self.assertIn('Rechazos de admisión registrados: 1',text);self.assertIn('−2 reales del driver registrados: 1',text)
 def test_reset_and_multiple_runs(self):
  self.assertIn('reinicio',m.cumulative([({'x':'7'},'a:1'),({'x':'1'},'a:2')],'x'))
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   for name in ['a','b']:(p/name).mkdir();(p/name/'session.partial').write_text('')
   with self.assertRaises(ValueError):m.summarize(p,ROOT/'scripts/analyze_sd_logs.py')
if __name__=='__main__':unittest.main()
