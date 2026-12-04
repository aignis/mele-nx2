"""Extra adapter boundaries; first run the unchanged strict T2958 bank."""
from pathlib import Path
import argparse,subprocess,json,hashlib,fcntl,resource
p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--strict-out',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
git=['/mnt/c/Program Files/Git/cmd/git.exe','-C','V:/masseffect/me1-sw2']
commit=subprocess.check_output([*git,'rev-parse',a.commit+'^{commit}'],text=True).strip()
blob=lambda path:subprocess.check_output([*git,'show',commit+':'+path])
sha=lambda data:hashlib.sha256(data).hexdigest()
strict=json.loads((a.strict_out/'receipt.json').read_text())
assert strict['status']=='PASS_REGRESSION' and strict['budget_interface'] and len(strict['runs'])==58
assert strict['adapter_sha256']==sha(blob('runtime/cpp/emitted_step.h'))
assert subprocess.check_output([*git,'show',strict['adapter_commit']+':runtime/cpp/emitted_step.h'])==blob('runtime/cpp/emitted_step.h')
for name in ['run.py','bank.cpp']:
 assert Path(__file__).parent.parent.joinpath('t2958',name).read_bytes().replace(b'\r\n',b'\n')==blob('scripts/t2958/'+name)
 # The strict bank is pinned byte-for-byte to the requested revision.
 original=subprocess.check_output([*git,'show','2688c98f:scripts/t2958/'+name]);assert blob('scripts/t2958/'+name)==original
assert (a.strict_out/'source/bank.cpp').read_bytes()==blob('scripts/t2958/bank.cpp')
for row in strict['runs']:assert sha((a.strict_out/row['log']).read_bytes())==row['sha256']
a.out.mkdir(parents=True,exist_ok=False)
bank=a.out/'bank.cpp';bank.write_bytes(blob('scripts/t2969/bank.cpp'))
assert bank.read_bytes()==Path(__file__).with_name('bank.cpp').read_bytes().replace(b'\r\n',b'\n')
cmd=[x for x in strict['command'] if not x.endswith(('/tree.cpp','/candidate.cpp'))]
cmd=[str(bank) if x.endswith('/bank.cpp') else x for x in cmd]
cmd[cmd.index('-o')+1]=str(a.out/'boundary.elf')
r=subprocess.run(cmd,capture_output=True,text=True);(a.out/'build.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
runs=[]
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for mode,error in [('positive',None),('overcount','emitted instruction count exceeds budget'),('zero','quota exhausted'),('foreign','emitted context/dispatcher'),('null','emitted context/dispatcher')]:
  r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(a.out/'boundary.elf')]+([] if error is None else [mode]),capture_output=True,text=True,timeout=30)
  (a.out/(mode+'.log')).write_text(r.stdout+r.stderr)
  assert (r.returncode!=0 and error in r.stderr) if error else (r.returncode==0 and 'PASS terminal' in r.stdout),(mode,r.stdout,r.stderr)
  runs.append(dict(mode=mode,returncode=r.returncode,sha256=sha((a.out/(mode+'.log')).read_bytes())))
receipt=dict(task='T2969',status='PASS',commit=commit,strict_cases=58,strict_receipt_sha256=sha((a.strict_out/'receipt.json').read_bytes()),strict_out=str(a.strict_out),header_sha256=sha(blob('runtime/cpp/emitted_step.h')),boundary_source_sha256=sha(bank.read_bytes()),binary_sha256=sha((a.out/'boundary.elf').read_bytes()),runs=runs,command=cmd,limits=['Frozen T2950 generated bodies and dependencies retained by strict bank hash checks.','QEMU only; no NRO or performance claim.','Void bridge intentionally remains single-instruction; block callers must use budget signature.'])
(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='PASS',strict_cases=58,boundary_cases=len(runs))))
