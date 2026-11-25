from pathlib import Path
import ast,json,re,subprocess,sys,hashlib,resource
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));sys.path.insert(0,str(r))
from tools.rewrite_guest_stores import rewrite,thunk
parsed=ast.parse((r/'tests/spin_yield/run_contract.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in ('snapshot','seed_gpr')],type_ignores=[]),'<snapshot helpers>','exec'),scope);snapshot,seed=scope['snapshot'],scope['seed_gpr']
forms={};rows=[];a='.text\n'
# All tests compare the full 800-byte architectural snapshot, including SP.
for name,instruction,setup,expected in [
 ('vector','str q0, [x28, x16]',' mov x24,#0\n mov x25,#16\n mov x16,x24\n add x16,x16,x25\n add x16,x16,#0x14\n dmb ish\n',''),
 ('indexed','str d28, [x5, w17, uxtw #3]',' add x5,x28,#64\n mov w17,#8\n',''),
 ('ldadd','ldaddal w0, w17, [x16]',' add x16,x28,#192\n mov w0,#5\n',' mov x9,#42\n str x9,[sp,#136]\n'),
 ('casp','caspal x0, x1, x2, x3, [x16]',' add x16,x28,#256\n mov x0,#11\n mov x1,#22\n mov x2,#55\n mov x3,#66\n',' mov x9,#33\n str x9,[sp,#0]\n mov x9,#44\n str x9,[sp,#8]\n')]:
 converted,sites=rewrite(' '+instruction+'\n',forms);assert len(sites)==1
 # Force an IP0/IP1-clobbering veneer, as a distant CALL26 linker stub may do.
 symbol=sites[0]['symbol'];converted=converted.replace('bl '+symbol,'bl '+name+'_veneer')
 a+='.global '+name+'_probe\n'+name+'_probe:\n sub sp,sp,#2400\n'+snapshot(1600)
 a+=''.join(seed(i) for i in range(31))+' adrp x16,.Lpatterns\n add x16,x16,:lo12:.Lpatterns\n'
 a+=''.join(' ldr q%d,[x16,#%d]\n'%(i,i*16) for i in range(32))
 a+=' mov x16,#0xa0000000\n msr nzcv,x16\n mov x16,#0x400000\n msr fpcr,x16\n mov x16,#0x9f\n msr fpsr,x16\n ldr x28,[sp,#1600]\n'+seed(16)+setup
 a+=snapshot(0)+converted+snapshot(800)+expected
 a+=' mov x0,#0\n add x1,sp,#800\n mov x2,#0\n1:\n ldr x3,[sp,x2]\n ldr x4,[x1,x2]\n cmp x3,x4\n b.ne 2f\n add x2,x2,#8\n cmp x2,#800\n b.lo 1b\n b 3f\n2:\n add x0,x2,#1\n3:\n str x0,[sp,#1592]\n'+snapshot(1600,True)+' ldr x0,[sp,#1592]\n add sp,sp,#2400\n ret\n'
 a+=name+'_veneer:\n mov x16,#0xdead\n mov x17,#0xbeef\n b '+symbol+'\n'
 rows.append(dict(name=name,instruction=instruction,symbol=symbol))
# Production 0x110912 block as a callable generated function, separate from snapshots.
source=Path('/home/icasula/e1-t22-two-core-evidence/b1/sources/code_018.s');text=source.read_text();start=re.search(r'^\s*// 0x110912:[^\n]*',text,re.M);n=re.search(r'^\s*// 0x',text[start.end():],re.M);block=text[start.start():start.end()+n.start()];converted,sites=rewrite(block,forms);assert sites[0]['bytes']==16
for label,body in [('generated_110912',converted),('raw_110912',block)]:
 a+='.global '+label+'\n'+label+':\n stp x24,x25,[sp,#-32]!\n stp x28,x30,[sp,#16]\n mov x28,x0\n mov x24,x1\n mov x25,#64\n ldr q0,[x2]\n'+body+' ldp x28,x30,[sp,#16]\n ldp x24,x25,[sp],#32\n ret\n'
a+='.section .rodata\n.p2align 4\n.Lpatterns:\n'+''.join(' .byte '+','.join(str((reg*17+lane*7+1)&255) for lane in range(16))+'\n' for reg in range(32))
(o/'probe.S').write_text(a);(o/'thunks.S').write_text('.text\n'+''.join(thunk(k,*v) for k,v in forms.items())+'.section .note.GNU-stack,"",%progbits\n')
(o/'origin.json').write_text(json.dumps(dict(file='code_018.s',guest_pc='0x110912',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),original_block=block,generated_block=converted,cases=rows),indent=2))
cpu_only='--cpu-only' in sys.argv
flags=(['-DLIFT_GUEST_STORE_CPU_ONLY'] if cpu_only else [])+['-static','-no-pie','-O2','-g','-mcpu=cortex-a78','-pthread','-DLIFT_SYNC_CHECKS','-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/bare')]
cmd=['aarch64-linux-gnu-gcc',*flags,str(r/'tests/t40_guest_store/contract.c'),str(o/'probe.S'),str(o/'thunks.S'),str(r/'runtime/switch/source/lift_guest_store.c'),str(r/'runtime/switch/source/lift_sync.c'),str(r/'runtime/bare/guest_context.c'),'-o',str(o/'contract')]
q=subprocess.run(cmd,capture_output=True,text=True);(o/'build.log').write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
results=[]
for mode,expected in ([('normal',0)] if cpu_only else [('normal',0),('zero',-6),('unknown',-6),('held',-6),('context',0)]):
 q=subprocess.run(['qemu-aarch64-static','-cpu','max',str(o/'contract'),mode],capture_output=True,text=True,timeout=30);(o/(mode+'.log')).write_text(q.stdout+q.stderr);print(mode,q.returncode,q.stdout,q.stderr,flush=True);assert q.returncode==expected
 results.append(dict(mode=mode,rc=q.returncode))
(o/'results.json').write_text(json.dumps(dict(command=cmd,results=results),indent=2))
