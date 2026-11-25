#!/usr/bin/env python3
"""Exercise the exact active detector in a fake proc tree, without starting QEMU."""
from pathlib import Path as RealPath
import ast,json,hashlib,tempfile,os,subprocess
ROOT=RealPath(__file__).resolve().parents[2]
ACTIVE=RealPath('/home/icasula/e1-t126-recover-t124/tests/t84_qemu/run.py')
source=ACTIVE.read_text()
validated=subprocess.check_output(['git','-C',str(ROOT),'show','950f4ac7:tests/t84_qemu/run.py'])
assert ACTIVE.read_bytes()==validated,'ACTIVE_RUNNER_CHANGED'
tree=ast.parse(source)
function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='qemus')
conflict=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='conflicts' for t in n.targets) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='sorted')
rows=[]
with tempfile.TemporaryDirectory(prefix='t129-fake-proc-',dir='/home/icasula') as tmp:
 proc=RealPath(tmp)
 def Path(value):return proc if str(value)=='/proc' else RealPath(value)
 ns=dict(Path=Path,os=os)
 exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),str(ACTIVE),'exec'),ns)
 from types import SimpleNamespace
 ns['child']=SimpleNamespace(pid=111)
 def run(name,pids,expected):
  for d in proc.iterdir():(d/'cmdline').unlink();d.rmdir()
  for pid,exe in pids.items():
   d=proc/str(pid);d.mkdir();(d/'cmdline').write_bytes(exe.encode()+b'\0fake-args\0')
  # An E3 reservation is intentionally present in the namespace: the active
  # expression does not consume it and must still report that QEMU as conflict.
  ns['verified_external_reservation']=dict(owner='E3 T128',pid=222,verified=True)
  exec(compile(ast.fix_missing_locations(ast.Module(body=[conflict],type_ignores=[])),str(ACTIVE),'exec'),ns)
  actual=ns['conflicts'];assert actual==expected,(name,actual,expected)
  rows.append(dict(case=name,external_reservation=ns['verified_external_reservation'],detected_conflicts=actual,status='PASS'))
 run('own_QEMU_only',{111:'/usr/bin/qemu-aarch64-static'},[])
 run('verified_T128_still_conflicts',{111:'/usr/bin/qemu-aarch64-static',222:'/usr/bin/qemu-aarch64-static'},[222])
 run('unreserved_QEMU_still_conflicts',{111:'/usr/bin/qemu-aarch64-static',333:'/usr/bin/qemu-aarch64'},[333])
 run('T128_plus_unreserved_both_conflict',{111:'/usr/bin/qemu-aarch64-static',222:'/usr/bin/qemu-aarch64-static',333:'/usr/bin/qemu-aarch64'},[222,333])
 run('non_QEMU_service_ignored',{111:'/usr/bin/qemu-aarch64-static',444:'/usr/bin/python3'},[])
 for d in proc.iterdir():(d/'cmdline').unlink();d.rmdir()
result=dict(task='T129',status='PASS',active_runner_sha256=hashlib.sha256(source.encode()).hexdigest(),runner_commit='950f4ac7',cases=rows,conclusion='No live external-PID reservation exemption exists. Do not start T128 until E1 T100 releases its flock; changing source cannot change the already compiled Python code and restarting would interrupt the validated battery.',scope='Isolated actual detector/expression with fake /proc, no second QEMU process and no candidate changes')
f=RealPath(__file__).parent/'evidence.json';f.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
