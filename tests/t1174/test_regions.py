import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/t1087'))
from region import analyze,reg_contract,Rejected,digest,cfg_digest
from emit import emit
CFG=Path('/mnt/v/masseffect/me1-sw2/out/t1087/cfg.json');SRC=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s');DIS=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c')
class Regions(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.cfg=json.loads(CFG.read_text());cls.spec=json.loads((R/'tests/t1174/regions/core_605120.json').read_text())
 def plan(self,cfg=None,spec=None,source=SRC,dispatch=DIS):
  active=spec or self.spec
  if cfg is not None:active={**active,'decoded_cfg_sha256':cfg_digest(cfg)}
  return analyze(cfg or self.cfg,active,source,dispatch)
 def changed(self,pc,fn):
  cfg=copy.deepcopy(self.cfg);i=next(i for b in cfg['blocks'] for i in b['Instructions'] if i['PC']==pc);fn(i);return cfg
 def test_full_core_no_constant_flags(self):
  p=self.plan();code=emit(p);self.assertEqual(len(p['instructions']),186);self.assertNotIn('s[31]=0x60000000',code);self.assertNotIn('ctx[0x9d]=((s[14]',code);self.assertIn('s[31]>>31',code)
 def test_new_prefix_closed(self):
  p=self.plan(spec=json.loads((R/'tests/t1174/regions/prefix_604f7c.json').read_text()));self.assertEqual(len(p['instructions']),11);self.assertEqual([i['flags']['kind'] for i in p['instructions']].count('imul32'),1);self.assertIn('rd(m,',emit(p,ordered=True))
 def test_interior_entry(self):
  c=self.changed(0x604f7a,lambda i:i['Args'][0].update(Imm=0x605123-i['End']))
  with self.assertRaisesRegex(Rejected,'interior entry'):self.plan(c)
 def test_extra_exit(self):
  c=self.changed(0x605135,lambda i:i['Args'][0].update(Imm=0x604f60-i['End']))
  with self.assertRaisesRegex(Rejected,'region exit'):self.plan(c)
 def test_mid_instruction(self):
  with self.assertRaisesRegex(Rejected,'unaligned'):self.plan(spec={**self.spec,'entry':0x605121})
 def test_source_hash(self):
  with self.assertRaisesRegex(Rejected,'source hash'):self.plan(spec={**self.spec,'source_sha256':'0'*64})
 def test_decoder_hash(self):
  with self.assertRaisesRegex(Rejected,'decoder revision'):self.plan(cfg={**self.cfg,'decoder_revision':'unknown'})
 def test_duplicate_pc(self):
  c=copy.deepcopy(self.cfg);c['blocks'][0]['Instructions'].append(c['blocks'][0]['Instructions'][0])
  with self.assertRaisesRegex(Rejected,'duplicate'):self.plan(c)
 def test_indirect_branch(self):
  c=self.changed(0x605135,lambda i:i.update(Args=[dict(Kind='reg',Reg='RAX')]))
  with self.assertRaisesRegex(Rejected,'indirect'):self.plan(c)
 def test_unknown_successor(self):
  c=self.changed(0x605135,lambda i:i['Args'][0].update(Imm=1))
  with self.assertRaisesRegex(Rejected,'successor'):self.plan(c)
 def test_dispatch_entry(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'dispatch.c';p.write_text('0x605123')
   with self.assertRaisesRegex(Rejected,'dispatcher'):self.plan(dispatch=p)
 def test_unknown_lowering(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'original.s';p.write_text(SRC.read_text().replace('subs w3, w22, #8','msr nzcv,x9\n    subs w3, w22, #8',1))
   with self.assertRaisesRegex(Rejected,'lowering'):self.plan(source=p,spec={**self.spec,'source_sha256':digest(p)})
 def test_skipped_flag_is_not_idealized(self):
  p=self.plan();x=next(i for i in p['instructions'] if i['instruction']['PC']==0x6051de);self.assertEqual(x['flags']['kind'],'preserve')
 def test_carry_normalization_on_mov(self):
  p=self.plan();x=next(i for i in p['instructions'] if i['instruction']['PC']==0x605227);self.assertTrue(x['flags']['carry_flip']);self.assertEqual(x['flags']['defines'],['C'])
 def test_shift_zero_count_preserves_flags(self):
  p=self.plan();x=next(i for i in p['instructions'] if i['instruction']['PC']==0x605147);self.assertEqual(x['flags']['must_define'],[])
 def test_subregister_zero_extend(self):
  c=reg_contract(dict(Op='MOV',Args=[dict(Kind='reg',Reg='EAX'),dict(Kind='reg',Reg='EBX')]),True);self.assertEqual(c['writes']['19'],2**64-1);self.assertEqual(c['reads']['20'],2**32-1)
 def test_subregister_partial(self):
  c=reg_contract(dict(Op='MOV',Args=[dict(Kind='reg',Reg='AL'),dict(Kind='reg',Reg='BL')]),True);self.assertEqual(c['writes']['19'],255)
 def test_nonfallthrough_entry_rejected(self):
  with self.assertRaisesRegex(Rejected,'non-fallthrough'):
   self.plan(spec={**self.spec,'entry':0x6051d6,'end':0x6051d8,'exits':[0x6051d8]})
 def test_high_byte_rejected(self):
  with self.assertRaisesRegex(Rejected,'subregister'):reg_contract(dict(Op='MOV',Args=[dict(Kind='reg',Reg='AH'),dict(Kind='imm',Imm=1)]),True)
if __name__=='__main__':unittest.main()
