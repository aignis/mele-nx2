import json,tempfile,unittest,copy
from pathlib import Path
import pairs
class Checks(unittest.TestCase):
 def test_eight_pair_reduction(self):
  rows=[dict(mode='instruction' if i%2==0 else 'block',timing=dict(ns_per_traversal=100 if i%2==0 else 90))for i in range(16)]
  r=pairs.evaluate(rows);self.assertAlmostEqual(r['paired_mean_percent'],-10);self.assertEqual(r['modes']['block']['median'],90)
 def test_artifact_and_equivalence_gates(self):
  with tempfile.TemporaryDirectory()as tmp:
   root=Path(tmp);m=dict(pairs=8,repetitions=256,stabilize_seconds=30);inputs={'tree.cpp':'x'};helper={'commit':'h','sha256':'f'}
   for mode in ('instruction','block'):
    exe=root/(mode+'.elf');exe.write_bytes(mode.encode());receipt=root/(mode+'.json')
    b=dict(diagnostics=False,binary=dict(sha256=pairs.sha(exe)),inputs=inputs,exports={'tests/t2894/flags.h':helper},helper_commit='h',backend='instruction' if mode=='instruction' else 'candidate',candidate_source_sha256='candidate-source')
    receipt.write_text(json.dumps(b));m[mode]=dict(receipt=str(receipt),receipt_sha256=pairs.sha(receipt),binary=str(exe),binary_sha256=pairs.sha(exe))
   eq=root/'equivalence.json';e=dict(mode='CANDIDATE_COMPARISON',returncode=0,resume_flags=True,helpers_commit='h',helper_blobs={'flags.h':'f'},inputs=inputs,result='PASS cases=1152 callbacks=576 unique_pcs=110\nT2898 resume_flags cases=16512',compiled_inputs={'candidate.cpp':'candidate-source'});eq.write_text(json.dumps(e));m['equivalence']=dict(receipt=str(eq),sha256=pairs.sha(eq));pairs.gate(m)
   for key,bad in [('returncode',1),('resume_flags',False),('mode','REFERENCE_SELF_CHECK_ONLY'),('compiled_inputs',{'candidate.cpp':'other'})]:
    v=copy.deepcopy(e);v[key]=bad;eq.write_text(json.dumps(v));m['equivalence']['sha256']=pairs.sha(eq)
    with self.assertRaises(AssertionError):pairs.gate(m)
   eq.write_text(json.dumps(e));m['equivalence']['sha256']=pairs.sha(eq);Path(m['block']['binary']).write_bytes(b'changed')
   with self.assertRaises(AssertionError):pairs.gate(m)
if __name__=='__main__':unittest.main()
