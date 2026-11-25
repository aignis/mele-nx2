from pathlib import Path
import unittest,tempfile,sys,json,shutil
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests/t135_combined'))
from verify_host_sources import snapshot,verify,INPUTS,sha
class Provenance(unittest.TestCase):
 def test_actual_stale_T135_copy(self):
  with self.assertRaisesRegex(RuntimeError,'STALE_HOST_GENERATOR_SNAPSHOT'):snapshot('/home/icasula/e2-t135-combined','/home/icasula/e2-t135-combined/out/t135/host/project')
 def test_actual_unpinned_T135_build(self):
  with self.assertRaisesRegex(RuntimeError,'HOST_GENERATOR_PROVENANCE_MISSING'):verify('/home/icasula/e2-t135-combined/out/t135/host/build.json')
 def test_pinned_generated_artifact_then_mutation(self):
  with tempfile.TemporaryDirectory(dir='/home/icasula',prefix='t139-provenance-') as temp:
   project=Path(temp)/'project'
   for rel in INPUTS:
    target=project/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,target)
   generated=Path(temp)/'gnm.c';shutil.copyfile('/home/icasula/e1-t139-fixed-host/sw_gnm_driver.c',generated)
   rows=snapshot(ROOT,project);manifest=Path(temp)/'build.json';manifest.write_text(json.dumps(dict(source_root=str(ROOT),project=str(project),generator_inputs=rows,generated_gnm=dict(path=str(generated),sha256=sha(generated)))))
   self.assertTrue(verify(manifest))
   generated.write_text(generated.read_text()+'\n/* modified */\n')
   with self.assertRaisesRegex(RuntimeError,'GENERATED_GNM_CHANGED'):verify(manifest)
 def test_changed_snapshot_rejected(self):
  with tempfile.TemporaryDirectory(dir='/home/icasula',prefix='t139-snapshot-') as temp:
   project=Path(temp)
   for rel in INPUTS:
    target=project/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,target)
   (project/'scripts/patch_pm4_driver.py').write_text('stale')
   with self.assertRaisesRegex(RuntimeError,'STALE_HOST_GENERATOR_SNAPSHOT'):snapshot(ROOT,project)
if __name__=='__main__':unittest.main(verbosity=2)
