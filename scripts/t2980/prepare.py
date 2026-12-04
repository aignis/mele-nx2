"""Direct F4 corpus prefix against T2915 with one shared atexit provider."""
from pathlib import Path
import json,shutil,hashlib,subprocess,argparse
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=False)
R=Path('/mnt/v/masseffect/me1-sw2');B=R/'out/t2974/normalized';r=json.loads((B/'receipt.json').read_text());S=O/'source';shutil.copytree(B/'source',S)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in r['compiled_inputs'].items():assert sha(S/n)==h,n
corpus=R/'out/t2354-f41/sources/code_000.s';text=corpus.read_text();start=text.index('_fn_0x80:');end=text.index('    // 0xb2:',start);prefix=text[start:end]
# Preserve host callee-saved GPR/vector state; guest initial registers come from c.
asm='.text\n.global run_reference\nrun_reference:\n sub sp,sp,#368\n'
for i in range(6):asm+=f' stp x{19+2*i},x{20+2*i},[sp,#{16*i}]\n'
asm+=' str x0,[sp,#96]\n mrs x16,fpcr\n str x16,[sp,#104]\n mrs x16,fpsr\n str x16,[sp,#112]\n'
for i in range(4):asm+=f' stp q{8+2*i},q{9+2*i},[sp,#{128+32*i}]\n'
regs=[19,21,22,20,26,25,23,24,8,9,10,11,12,13,14,15]
for i,reg in enumerate(regs):asm+=f' ldr x{reg},[x0,#{8*i}]\n'
asm+=' ldr x27,[x0,#136]\n ldr x28,[x0,#816]\n mov x16,#0x20000000\n msr nzcv,x16\n msr fpcr,xzr\n msr fpsr,xzr\n'
for i in range(32):asm+=f' movi v{i}.16b,#0\n'
asm+=' bl _fn_0x80\n brk #0\nreference_done:\n ldr x0,[sp,#96]\n'
for i,reg in enumerate(regs):asm+=f' str x{reg},[x0,#{8*i}]\n'
asm+=' mov x16,#0x20\n str x16,[x0,#128]\n'
for i in range(32):asm+=f' str q{i},[x0,#{160+16*i}]\n'
asm+=' ldr x16,[sp,#104]\n msr fpcr,x16\n ldr x16,[sp,#112]\n msr fpsr,x16\n'
for i in range(4):asm+=f' ldp q{8+2*i},q{9+2*i},[sp,#{128+32*i}]\n'
for i in range(6):asm+=f' ldp x{19+2*i},x{20+2*i},[sp,#{16*i}]\n'
asm+=' add sp,sp,#368\n ret\n'+prefix+'\n_fn_0x20:\n add sp,sp,#16\n b reference_done\n_fn_0x1cf6380:\n add x26,x26,#8\n ret\n_fn_0x1cf6390:\n adrp x0,_shim_unresolved_stub\n add x0,x0,:lo12:_shim_unresolved_stub\n movz x1,#0x6390\n movk x1,#0x1cf,lsl #16\n b _recomp_call_shim\n'
(S/'reference.S').write_text(asm)
b=(S/'bank.cpp').read_text();b=b.replace('static GuestContext final_context;', '''extern "C" void run_reference(GuestContext*);
static Executor*active_executor;
extern "C" void __wrap_host_shim_hit(const void*,uint64_t site,LiftHleCall*call){
 assert(site==0x1cf6390&&active_executor);Route r{};assert(resolve_atexit(site,r));
 call->result={};call->result.value=provider(*active_executor,r,call->args,call->result);
}
extern "C" void*lift_guest_context_current();
extern "C" void lift_guest_context_reset(void*);
static GuestContext final_context;''')
b=b.replace(' struct timespec t0,t1;', ' active_executor=&e;lift_guest_context_reset(lift_guest_context_current());\n struct timespec t0,t1;')
b=b.replace(' e.run_until(0x20,0x2faffd0);', '''
#ifdef F4_MODE
 run_reference(&c);
#else
 e.run_until(0x20,0x2faffd0);
#endif
''')
(S/'bank.cpp').write_text(b)
commands=[]
for mode in ['instruction','block']:
 c=r['commands'][0 if mode=='instruction' else 1].copy();c=[x.replace(str(B/'source'),str(S)).replace(str(B/(mode+'.elf')),str(O/(mode+'.elf')))for x in c]
 if mode=='instruction':c.insert(1,'-DF4_MODE')
 c.insert(-2,str(S/'reference.S'));c.insert(-2,'-Wl,--wrap=host_shim_hit');commands.append(c)
 run=subprocess.run(c,capture_output=True,text=True);(O/(mode+'-build.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr[-2000:]
logs=[]
for mode in ['instruction','block']:
 p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(O/(mode+'.elf'))],capture_output=True,text=True);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;logs.append(json.loads(p.stdout.splitlines()[-1]))
assert logs[0]['checksum']==logs[1]['checksum'],logs
receipt=dict(task='T2980',status='QEMU_DIRECT_F4_CPP_PREFIX_PARITY',adapter_commit=r['adapter_commit'],commands=commands,qemu=logs,binaries={m:dict(binary=str(O/(m+'.elf')),binary_sha256=sha(O/(m+'.elf')))for m in ['instruction','block']},compiled_inputs={str(p.relative_to(S)):sha(p)for p in S.rglob('*')if p.is_file()and '__pycache__'not in str(p)},corpus_source_sha256=sha(corpus),prefix_assembly=prefix,providers='Same provider() and dispatch_atexit registry; F4 uses inherited actual HLE bridge through wrapped host_shim_hit. _init_env same no-op guest RET semantics. Both atexit additions timed.',boundary='F4 original prefix through CALL 0x20; boundary shim exits without executing constructors; entry/exit register transport timed',observables='all GPRs, fixed initial flags, 32 vector halves, 64MiB, callbacks in order and return values checked; no callbacks executed')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS QEMU F4/CPP identical state and ordered real registrations')
