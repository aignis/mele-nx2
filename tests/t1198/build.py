from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];T=R/'tests/t1198';O=R/'out/t1198/build';O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json');v=json.loads(prior.read_text())['variants']['control'];assert sha(v['binary'])==v['sha256']
base=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/project/runtime/bare')
src=(base/'dispatch_guest.S').read_text()
src=src.replace('#608','#832')
src=src.replace('    CACHE_STORE\n    ldr  x3, [sp, #16]', '''    CACHE_STORE
    str x16,[sp,#824]
    mrs x0,fpcr
    str x0,[sp,#808]
    mrs x0,fpsr
    str x0,[sp,#816]
    add x0,sp,#608
    ldr x1,[sp,#16]
    mov x2,x16
    mov x3,x24
    mov x4,x23
    mov x5,x22
    mov x6,x19
    mov x7,x26
    bl poll_enter
    ldr x1,[sp,#808]
    msr fpcr,x1
    ldr x1,[sp,#816]
    msr fpsr,x1
    ldr x16,[sp,#824]
    ldr  x3, [sp, #16]''',1)
src=src.replace('    blr  x16                  // incoming LR survives the target thanks to RELEASE below','''    blr  x16                  // original target
    add x0,sp,#608
    bl poll_leave_bridge''',1)
(O/'dispatch_guest.S').write_text(src)
commands=[]
def run(c):
 commands.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
for name,path in [('dispatch_guest',O/'dispatch_guest.S'),('poll_trace',T/'poll_trace.c'),('observer',T/'observer.S')]:
 run(['aarch64-linux-gnu-gcc','-O2','-g','-Wall','-Wextra','-I'+str(base),'-c',str(path),'-o',str(O/(name+'.o'))])
link=v['commands'][1][:];old=next(x for x in link if x.endswith('/dispatch_guest.o'));link[link.index(old)]=str(O/'dispatch_guest.o');link[link.index('-o')+1]=str(O/'lift-host');link=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in link];link+=['-Wl,--wrap=main',str(O/'poll_trace.o'),str(O/'observer.o')];run(link)
(O/'build.json').write_text(json.dumps(dict(binary=str(O/'lift-host'),sha256=sha(O/'lift-host'),commands=commands,reference_sha256=v['sha256'],bank='85863e1b',unchanged_inputs={x:sha(x) for x in v['commands'][1] if x.endswith(('.o','.a')) and x!=old}),indent=2)+'\n');print('BUILD PASS',O)
