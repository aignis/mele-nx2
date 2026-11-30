import json,sys,copy,unittest,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/t1087'))
from region import analyze,Rejected,cfg_digest,digest
from emit import emit
CFG=Path('/mnt/v/masseffect/me1-sw2/out/t1190/cfg.json');SRC=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s');DIS=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c')
class Whole(unittest.TestCase):
 def setUp(self):self.cfg=json.loads(CFG.read_text());self.spec=json.loads((R/'tests/t1190/region.json').read_text())
 def plan(self,dispatch=DIS,source=SRC):
  self.spec['decoded_cfg_sha256']=cfg_digest(self.cfg);return analyze(self.cfg,self.spec,source,dispatch)
 def instruction(self,op):return next(i for b in self.cfg['blocks'] for i in b['Instructions'] if i['Op']==op)
 def test_full(self):self.assertEqual(len(self.plan()['instructions']),110);self.assertIn('return s[16]',emit(self.plan()))
 def test_indirect(self):self.instruction('JMP')['Args'][0]={'Kind':'reg','Reg':'RAX'};self.assertRaises(Rejected,self.plan)
 def test_call(self):self.instruction('MOV')['Op']='CALL';self.assertRaises(Rejected,self.plan)
 def test_unknown(self):self.instruction('MOV')['Op']='IN';self.assertRaises(Rejected,self.plan)
 def test_exit(self):self.instruction('JMP')['Args'][0]['Imm']=0x6042a0-self.instruction('JMP')['End'];self.assertRaises(Rejected,self.plan)
 def test_extent(self):self.spec['end']-=1;self.assertRaises(Rejected,self.plan)
 def test_interior_dispatch(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'dispatch';p.write_text('0x604180');self.assertRaises(Rejected,self.plan,p)
 def test_simd_width(self):
  self.instruction('VMOVUPS')['MemBytes']=64;self.assertRaises(Rejected,lambda:emit(self.plan()))
 def test_stack_width(self):self.instruction('PUSH')['Args'][0]['Reg']='EBP';self.assertRaises(Rejected,self.plan)
 def test_ret_immediate(self):self.instruction('RET')['Args']=[dict(Kind='imm',Imm=8)];self.assertRaises(Rejected,self.plan)
 def test_unreviewed_lowering(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'source';p.write_text(SRC.read_text().replace('csel w21, w23, w21, gt','csel w21, w23, w21, lt',1));self.spec['source_sha256']=digest(p);self.assertRaises(Rejected,self.plan,DIS,p)
if __name__=='__main__':unittest.main()
