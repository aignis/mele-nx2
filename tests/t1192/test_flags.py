import sys,unittest,copy,json
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/t1087'))
from flag_materialization import policy,prune
from region import FLAGS,analyze
from emit import emit
class Flags(unittest.TestCase):
 def item(self,pc,defs=(),uses=(),succ=(),op='ADD',must=None,**kw):
  return dict(instruction=dict(PC=pc,Op=op,Args=[]),flags=dict(defines=list(defs),uses=list(uses),must_define=list(defs if must is None else must)),successors=list(succ),**kw)
 def policy(self,*items):return policy(dict(instructions=list(items)))
 def test_dead(self):self.assertEqual(self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,'NZCV'))[1]['omit'],list('CNVZ'))
 def test_exit(self):self.assertEqual(self.policy(self.item(1,'NZCV'))[1]['omit'],[])
 def test_read(self):self.assertNotIn('Z',self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,uses='Z',succ=[3]),self.item(3,'NZCV'))[1]['omit'])
 def test_diamond(self):self.assertNotIn('Z',self.policy(self.item(1,'NZCV',succ=[2,3]),self.item(2,'NZCV'),self.item(3,uses='Z',succ=[2]))[1]['omit'])
 def test_join_all_kill(self):self.assertEqual(self.policy(self.item(1,'NZCV',succ=[2,3]),self.item(2,'NZCV'),self.item(3,'NZCV'))[1]['omit'],list('CNVZ'))
 def test_loop(self):self.assertNotIn('C',self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,uses='C',succ=[2,3]),self.item(3,'NZCV'))[1]['omit'])
 def test_shift_zero(self):self.assertEqual(self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,'NZCV',must=[]))[1]['omit'],[])
 def test_partial(self):self.assertEqual(self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,'NZV'))[1]['omit'],list('NVZ'))
 def test_unknown_exit(self):self.assertEqual(self.policy(self.item(1,'NZCV',succ=[999]))[1]['omit'],[])
 def test_observers(self):
  for k in ['helper','aliasing','reentry','observable']:
   pol=self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,'NZCV',succ=[3],**{k:True}),self.item(3,'NZCV'))
   self.assertEqual(pol[1]['omit'],[]);self.assertEqual(pol[2]['omit'],[])
 def test_memory(self):
  x=self.item(2,'NZCV');x['instruction']['Args']=[dict(Kind='mem')]
  self.assertEqual(self.policy(self.item(1,'NZCV',succ=[2]),x)[1]['omit'],[])
 def test_opaque(self):self.assertEqual(self.policy(self.item(1,'NZCV',succ=[2]),self.item(2,'NZCV',op='CALL'))[1]['omit'],[])
 def test_pf_af_never_removed(self):self.assertEqual(self.policy(self.item(1,FLAGS,succ=[2]),self.item(2,FLAGS))[1]['omit'],list('CNVZ'))
 def test_shift_internal_dependency(self):
  a=self.item(1,'NZCV',succ=[2],op='SHL');a['flags']['kind']='shift'
  b=self.item(2,'NZC',uses='V');b['flags']['kind']='preserve'
  source='L_1:; COVER(0); // shift\nn=(r>>31)&1;z=!r;v=(n!=saved_c);c=saved_c;\nL_2:; COVER(1); // exit\n'
  self.assertIn('n=(r>>31)&1;',prune(source,dict(instructions=[a,b])))
 def test_branch_internal_carry(self):
  a=self.item(1,'C',uses='C',succ=[2],op='JA');a['flags'].update(kind='preserve',carry_flip=True,branch_condition='hi')
  b=self.item(2,'NZCV');b['flags']['kind']='logical'
  source='L_1:; COVER(0); // branch\nc=!c;if(c&&!z)goto L_2;\nL_2:; COVER(1); // kill\n'
  self.assertIn('c=!c;',prune(source,dict(instructions=[a,b])))
 def test_source(self):
  plan=analyze(json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1190/cfg.json').read_text()),json.loads((R/'tests/t1190/region.json').read_text()),Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s'),Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c'))
  old=emit(plan,'lift_cpp_decode_604110');new=emit(plan,'lift_cpp_decode_604110',dead_flags=True)
  self.assertEqual(old,(R/'runtime/switch/source/lift_cpp_decode.cpp').read_text())
  self.assertNotEqual(old,new)
  # The entire ordered stream of accesses, barriers and PF/AF stores survives.
  for prefix in ['ctx[','rd','wr','s[31]=']:
   self.assertEqual([x.strip() for x in old.split(';') if prefix in x and not x.strip().startswith('//')], [x.strip() for x in new.split(';') if prefix in x and not x.strip().startswith('//')])
if __name__=='__main__':unittest.main()
