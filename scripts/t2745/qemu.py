from pathlib import Path
import subprocess,tarfile,io,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2745/qemu';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)]
p=O/'point.c';p.write_bytes(subprocess.check_output(G+['show','entrega/2734-typed-point:tests/t2734/point.c']))
rows=[]
for task,srcs,cc in [('calibration',[p,W/'runtime/switch/source/lift_calibration.c'],'aarch64-linux-gnu-gcc'),('t2715',[R/'out/t2715/source/test_va.cpp'],'aarch64-linux-gnu-g++'),('t2731',[R/'out/t2731/source/test_timestamp.cpp'],'aarch64-linux-gnu-g++')]:
 cmd=[cc,'-static','-O2','-I'+str(W/'runtime/switch/source'),'-I'+str(R/('out/'+task+'/source')),*map(str,srcs),'-o',str(O/task)]
 b=subprocess.run(cmd,capture_output=True,text=True);(O/(task+'-compile.log')).write_text(b.stdout+b.stderr);assert b.returncode==0,b.stderr
 run=['qemu-aarch64-static','-cpu','max',str(O/task)];p1=subprocess.run(run,capture_output=True,text=True);(O/(task+'.log')).write_text(p1.stdout+p1.stderr);assert p1.returncode==0,p1.stderr;rows.append(dict(task=task,command=cmd,run=run,rc=p1.returncode,stdout=p1.stdout,limits='Directed synthetic core test, not Horizon/Vulkan/physical execution'))
(O/'receipt.json').write_text(json.dumps(rows,indent=2));print('QEMU PASS',len(rows))
