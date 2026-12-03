from pathlib import Path
import subprocess,tarfile,io,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2745/qemu';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)]
p=O/'point.c';p.write_bytes(subprocess.check_output(G+['show','entrega/2734-typed-point:tests/t2734/point.c']))
rows=[]
source=O/'timestamp.cpp';source.write_text('#include "sample.h"\n#include <assert.h>\nint main(){using namespace TimestampProbe;T2720::Clock c;Samples a{250,1,14,1},b=a;Interval out{};assert(Ready(true,true,a));assert(!Ready(false,true,a));b.end++;assert(!CompareAndAdvance(c,a,b,8,2.5,out));assert(!c.started);assert(CompareAndAdvance(c,a,a,8,2.5,out));assert(out.delta==40&&out.delayed_delta==40);return 0;}\n')
for task,srcs,cc in [('calibration',[p,W/'runtime/switch/source/lift_calibration.c'],'aarch64-linux-gnu-gcc'),('t2715',[R/'out/t2715/source/test_va.cpp'],'clang++-19'),('t2731',[source],'clang++-19')]:
 cmd=[cc]+(['--target=aarch64-linux-gnu','-std=c++20','-stdlib=libc++','-nostdlib++']if cc.startswith('clang')else [])+['-static','-O2','-I'+str(W/'runtime/switch/source'),'-I'+str(R/('out/'+task+'/source')),*map(str,srcs),'-o',str(O/task)]
 b=subprocess.run(cmd,capture_output=True,text=True);(O/(task+'-compile.log')).write_text(b.stdout+b.stderr);assert b.returncode==0,b.stderr
 run=['qemu-aarch64-static','-cpu','max',str(O/task)];p1=subprocess.run(run,capture_output=True,text=True);(O/(task+'.log')).write_text(p1.stdout+p1.stderr);assert p1.returncode==0,p1.stderr;rows.append(dict(task=task,command=cmd,run=run,rc=p1.returncode,stdout=p1.stdout,limits='Directed synthetic core test, not Horizon/Vulkan/physical execution'))
v=O/'temporal.c';v.write_text('#include "runtime/switch/source/t2736/v2_primitives.h"\n#include <assert.h>\nint main(){unsigned char h[32],b[8];fv2_sha("abc",3,h);assert(h[0]==0xba&&h[1]==0x78&&h[31]==0xad);fv2_put(b,0x12345678,8);assert(b[0]==0x78&&b[3]==0x12&&b[7]==0);return 0;}\n')
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-I'+str(W),str(v),'-o',str(O/'temporal')];b=subprocess.run(cmd,capture_output=True,text=True);assert b.returncode==0,b.stderr
run=['qemu-aarch64-static','-cpu','max',str(O/'temporal')];r=subprocess.run(run,capture_output=True,text=True);assert r.returncode==0,r.stderr;rows.append(dict(task='t2736',command=cmd,run=run,rc=r.returncode,limits='Wire SHA256 and LE primitives only; producer capture tests reused, not full CP or GPU execution'))
(O/'receipt.json').write_text(json.dumps(rows,indent=2));print('QEMU PASS',len(rows))
