from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'));from bounded_dispatch_corpus import certificate
cases={
 'full':('// 0x10: CMP RAX, RBX\n subs x3,x19,x20\n strb w4,[x6,#0x9c]\n strb w5,[x6,#0x9d]\n',True),
 'live_carry':('// 0x10: ADC RAX, RBX\n',False),
 'live_parity':('// 0x10: JP .+4\n',False),
 'live_overflow':('// 0x10: JO .+4\n',False),
 'partial_inc':('// 0x10: INC RAX\n',False),
 'call':('// 0x10: CALL RAX\n',False),
 'jump':('// 0x10: JMP RAX\n',False),
 'ret':('// 0x10: RET\n',False),
 'omitted':('// 0x10: CMP RAX, RBX\n sub x3,x19,x20\n',False),
 'undefined_af':('// 0x10: TEST RAX, RBX\n',False),
 'unhandled':('// 0x10: UNKNOWN RAX\n',False)}
for name,(body,expected) in cases.items():assert certificate(body)['certified']==expected,name
(Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu')/'certificate-tests.json').write_text(json.dumps(dict(passed=len(cases),cases=list(cases)),indent=2));print('PASS',len(cases),'certificate edge cases')
