from pathlib import Path
import subprocess,json,hashlib,concurrent.futures
T=Path(__file__).parent
cases=json.loads((T/'scenario-definitions.json').read_text())
def one(c):
 q=T/('case-'+c['name']);out=T/'final-generated'/c['name'];out.mkdir(parents=True,exist_ok=True)
 target='V:/masseffect/me1-sw2/out/130-safe-flags-extended/tests/final-generated/'+c['name']
 subprocess.run([str(T/'generate.exe'),target,(q/'caller.bin').read_bytes().hex(),(q/'callee.bin').read_bytes().hex()],check=True,capture_output=True)
 results=[]
 for name in ['code_000.s','code_000_reg.c','dispatch.c','guest.bin']:
  old=(q/'generated'/name).read_bytes();new=(out/name).read_bytes();assert old==new,(c['name'],name)
  results.append(dict(file=name,sha256=hashlib.sha256(new).hexdigest()))
 proof=json.loads((q/'comparison.json').read_text());assert proof['status']=='PASS'
 for name,key in [('native.bin','native_sha256'),('arm.bin','arm_sha256')]:assert hashlib.sha256((q/name).read_bytes()).hexdigest()==proof[key]
 return dict(name=c['name'],files=results)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(one,cases))
(T/'codegen-equivalence.json').write_text(json.dumps(dict(status='PASS',scope='Final lifter without per-function UsesYmm hint produces byte-identical tested fixture source and guest image; compared raw native/QEMU output hashes too.',scenarios=len(results),results=results),indent=2))
print('Final codegen byte-equivalence PASS',len(results),'scenarios')
