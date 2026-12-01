from pathlib import Path
import subprocess,os,json
T=Path(__file__).parent;q=T/'case-regression-vptest';q.mkdir(exist_ok=True)
src=T/'case-vptest-xmm-reg';out='V:/masseffect/me1-sw2/out/130-safe-flags-extended/tests/'+q.name+'/generated'
subprocess.run([str(T/'generate.exe'),out,(src/'caller.bin').read_bytes().hex(),(src/'callee.bin').read_bytes().hex()],check=True)
r=subprocess.run(['python3',str(T/'pilot.py')],env=dict(os.environ,CASE='regression-vptest',MASK='0xcd5'),capture_output=True,text=True)
(T/'conservative-probe.log').write_text(r.stdout+r.stderr)
proof=json.loads((q/'comparison.json').read_text());print('UsesYmm=false differential:',proof['status'],'mismatching cases',len(proof['failures']))
