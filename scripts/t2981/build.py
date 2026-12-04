from pathlib import Path
import subprocess,json,hashlib,argparse,shutil,fcntl,re,os,resource
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--commit',required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=a.out;out.mkdir(parents=True,exist_ok=False);s=out/'source';s.mkdir()
root=Path('/mnt/v/masseffect/me1-sw2');prior=root/'out/t2901/final-block';proof=json.loads((prior/'receipt.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p in (prior/'sources').iterdir():
 if p.is_file():shutil.copyfile(p,s/p.name)
for path,h in proof['compiled_inputs'].items():assert sha(s/Path(path).name)==h,path
bp=root/'out/t2931/block/receipt.json';br=json.loads(bp.read_text());candidate=Path(br['candidate_origin'])
assert sha(candidate)==br['candidate_source_sha256'];shutil.copyfile(candidate,s/'candidate.cpp')
fields=['rax','rbx','rcx','rdx','rsi','rdi','rbp','rsp','fs_base','mem_base']+['r'+str(i) for i in range(8,16)]
(s/'offsets.cpp').write_text('#include "machine.h"\n#include <stddef.h>\n#define OFF(n) extern "C" unsigned off_##n=offsetof(GuestContext,n);\n'+''.join('OFF('+f+')\n' for f in fields))
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-fno-strict-aliasing','-fno-exceptions','-fno-rtti','-nostdinc++','-nostdlib++','-static','-march=armv8.4-a','-I'+str(s)]
r=subprocess.run(cc+['-S',str(s/'offsets.cpp'),'-o',str(s/'offsets.s')],capture_output=True,text=True);assert not r.returncode,r.stderr
o={f:int(re.search(r'off_'+f+r':.*?\.word\s+(\d+)',(s/'offsets.s').read_text(),re.S)[1]) for f in fields}
asm='.text\n.global native_tree\nnative_tree:\n stp x19,x20,[sp,#-144]!\n stp x21,x22,[sp,#16]\n stp x23,x24,[sp,#32]\n stp x25,x26,[sp,#48]\n stp x27,x28,[sp,#64]\n stp x29,x30,[sp,#80]\n str x0,[sp,#96]\n mov x16,x0\n'
regs={'rax':19,'rbx':20,'rcx':21,'rdx':22,'rsi':23,'rdi':24,'rbp':25,'rsp':26,'fs_base':27,'mem_base':28,**{'r'+str(i):i for i in range(8,16)}}
for f,n in regs.items():asm+=f' ldr x{n},[x16,#{o[f]}]\n'
asm+=' bl _fn_0x1753e10\n mrs x17,nzcv\n ldr x16,[sp,#96]\n'
for f,n in regs.items():
 if f not in ['mem_base','fs_base']:asm+=f' str x{n},[x16,#{o[f]}]\n'
asm+=' mov x0,x17\n ldp x21,x22,[sp,#16]\n ldp x23,x24,[sp,#32]\n ldp x25,x26,[sp,#48]\n ldp x27,x28,[sp,#64]\n ldp x29,x30,[sp,#80]\n ldp x19,x20,[sp],#144\n ret\n.global _recomp_guest_context_v2\n_recomp_guest_context_v2:\n adrp x16,f4_context\n add x16,x16,:lo12:f4_context\n ret\n.global _recomp_indirect_call\n_recomp_indirect_call:\n adrp x16,f4_callbacks\n ldr x17,[x16,:lo12:f4_callbacks]\n add x17,x17,#1\n str x17,[x16,:lo12:f4_callbacks]\n mov x19,#1\n add x26,x26,#8\n ret\n'
origins=[]
for name,pc in [('code_386.s','1753e10'),('code_245.s','e90700'),('code_149.s','771910')]:
 path=root/'out/t2354-f41/sources'/name;raw=path.read_text();start=raw.index('.globl _fn_0x'+pc+'\n');end=raw.index('.globl',start+7);piece=raw[start:end];asm+=piece;origins.append(dict(path=str(path),sha256=sha(path),entry=pc,slice_sha256=hashlib.sha256(piece.encode()).hexdigest()))
marker='.global _recomp_guest_context_v2'
wrapper=asm[:asm.index(marker)]
support=asm[asm.index(marker):asm.index('.globl _fn_0x1753e10')]
bodies=asm[asm.index('.globl _fn_0x1753e10'):]
# Checked copy retains the counter; timed copy's callback only returns 1.
timed_support=support[:support.index('.global _recomp_indirect_call')]+'.global _recomp_indirect_call\n_recomp_indirect_call:\n mov x19,#1\n add x26,x26,#8\n ret\n'
checked=(wrapper+bodies).replace('native_tree','native_tree_checked').replace('_fn_','_checked_fn_').replace('_recomp_indirect_call','_recomp_indirect_call_checked')
checked_callback=support[support.index('.global _recomp_indirect_call'):].replace('_recomp_indirect_call','_recomp_indirect_call_checked')
asm=wrapper+timed_support+bodies+checked+checked_callback
(s/'native.S').write_text(asm)
bank=(s/'bank.cpp').read_text();insert='extern "C" { unsigned char f4_context[256]{};uint64_t f4_callbacks;uint64_t native_tree(GuestContext*);uint64_t native_tree_checked(GuestContext*); }\n'
bank=bank.replace('static unsigned callbacks;', 'static unsigned callbacks;\n'+insert)
needle=' while(c.rip!=0x1234cafe){'
replace='''
#ifdef F4_BACKEND
 if(!quota)return false;
 auto before=f4_callbacks;uint64_t nzcv=CountCallbacks?native_tree_checked(&c):native_tree(&c);
 c.rip=0x1234cafe;c.cf=!(nzcv&(1ull<<29));c.zf=(nzcv>>30)&1;c.sf=(nzcv>>31)&1;c.of=(nzcv>>28)&1;c.pf=f4_context[0x9c];c.af=f4_context[0x9d];
 if constexpr(CountCallbacks)callbacks+=f4_callbacks-before;
 return true;
#endif
 while(c.rip!=0x1234cafe){'''
assert bank.count(needle)==2;bank=bank.replace(needle,replace,1)
# Print the first complete architectural mismatch before the original strict gate.
bank=bank.replace(' assert(!memcmp(&c,&expected,sizeof c));', ''' if(memcmp(&c,&expected,sizeof c)){printf("FIRST_CONTEXT");const unsigned char*l=(const unsigned char*)&c,*r=(const unsigned char*)&expected;for(size_t i=0;i<sizeof c;i++)if(l[i]!=r[i])printf(" offset=%zx cpp=%02x f4=%02x",i,l[i],r[i]);puts("");fflush(stdout);}assert(!memcmp(&c,&expected,sizeof c));''',1)
bank=bank.replace('flags<64','flags<(getenv("ME1_QUICK")?1u:64u)')
(s/'bank.cpp').write_text(bank)
commands=[]
r=subprocess.run(cc+['-c',str(s/'native.S'),'-o',str(out/'native.o')],capture_output=True,text=True);(out/'native-build.log').write_text(r.stdout+r.stderr);assert not r.returncode,r.stderr
for mode in ['f4','block']:
 cmd=cc+(['-DF4_BACKEND'] if mode=='f4' else [])+['-include',str(s/'diagnostics_off.h'),str(s/'tree.cpp'),str(s/'candidate.cpp'),str(s/'bank.cpp'),str(out/'native.o'),'-o',str(out/(mode+'.elf'))];commands.append(cmd)
 r=subprocess.run(cmd,capture_output=True,text=True);(out/(mode+'-build.log')).write_text(r.stdout+r.stderr);assert not r.returncode,r.stderr
runs=[]
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for mode in ['f4','block']:
  r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(out/(mode+'.elf'))],env={**os.environ,'ME1_TIMING_REPEATS':'1','ME1_QUICK':'1'},capture_output=True,text=True,timeout=120)
  (out/(mode+'.log')).write_text(r.stdout+r.stderr);runs.append(dict(mode=mode,returncode=r.returncode,output=r.stdout+r.stderr))
receipt=dict(task='T2981',commit=a.commit,status='PASS' if all(not r['returncode'] for r in runs) else 'FIRST_DISAGREEMENT',origins=origins,commands=commands,compiled={p.name:sha(p) for p in s.iterdir() if p.is_file()},runs=runs,binaries={m:sha(out/(m+'.elf')) for m in ['block','f4']},limits=['QEMU quick gate covers 18 entries (one initial flags pattern); timed Thor default retains all 1152 entries. Native checked and timed copies differ only in callback counter; timed callback has no counters.','Native bridge decodes final carry using F4 inverted convention; no guest instruction body edits.'])
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],runs=runs)))


