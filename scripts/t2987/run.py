from pathlib import Path
import subprocess,json,hashlib,os,argparse,fcntl
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
root=Path('/mnt/v/masseffect/me1-sw2');prior=root/'out/t2981-v7';out=a.out;out.mkdir(parents=True,exist_ok=False);src=out/'source';src.mkdir()
proof=json.loads((prior/'receipt.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name,h in proof['compiled'].items():
 q=prior/'source'/name;assert sha(q)==h; (src/name).write_bytes(q.read_bytes())
asm=(src/'native.S').read_text();wrapper,rest=asm.split('.global _recomp_guest_context_v2',1)
assert wrapper.count(' bl _fn_0x1753e10')==1
wrapper=wrapper.replace(' bl _fn_0x1753e10',""" .global t2987_f4_begin
t2987_f4_begin:
 isb
 mrs x17,cntvct_el0
 str x17,[sp,#104]
 bl _fn_0x1753e10""")
wrapper=wrapper.replace(' mrs x17,nzcv',""" .global t2987_f4_end
t2987_f4_end:
 isb
 mrs x0,cntvct_el0
 mrs x17,nzcv
 ldr x16,[sp,#104]
 sub x0,x0,x16
 adrp x16,native_ticks
 str x0,[x16,:lo12:native_ticks]""")
(src/'native.S').write_text(wrapper+'.global _recomp_guest_context_v2'+rest)
bank=(src/'bank.cpp').read_text().replace('uint64_t f4_callbacks;', 'uint64_t f4_callbacks;uint64_t native_ticks;')
bank=bank.replace('static uint64_t now_ns(){timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}', 'static inline uint64_t now_ticks(){uint64_t t;asm volatile("isb; mrs %0,cntvct_el0":"=r"(t)::"memory");return t;}')
old='uint64_t t0=now_ns();bool done=execute_tree<false>(c,quota);uint64_t t1=now_ns();'
new="""#ifdef F4_BACKEND
  uint64_t t0=0;bool done=execute_tree<false>(c,quota);uint64_t t1=native_ticks;
#else
  uint64_t t0=now_ticks();bool done=execute_tree<false>(c,quota);uint64_t t1=now_ticks();
#endif"""
assert old in bank;bank=bank.replace(old,new).replace('ns_per_traversal','ticks_per_traversal').replace('\\\"ns\\\"','\\\"ticks\\\"')
(src/'bank.cpp').write_text(bank)
cc=proof['commands'][0];base=cc[:cc.index('-include')];base=[x for x in base if x!='-DF4_BACKEND'];base=[('-I'+str(src)) if x.startswith('-I') else x for x in base]
def run(cmd,name):
 r=subprocess.run(cmd,capture_output=True,text=True);(out/name).write_text(r.stdout+r.stderr);assert not r.returncode,(name,r.stderr);return r
run(base+['-c',str(src/'native.S'),'-o',str(out/'native.o')],'native-build.log')
results=[]
for m in ['f4','block']:
 cmd=base+(['-DF4_BACKEND'] if m=='f4' else [])+['-include',str(src/'diagnostics_off.h'),str(src/'tree.cpp'),str(src/'candidate.cpp'),str(src/'bank.cpp'),str(out/'native.o'),'-o',str(out/(m+'.elf'))]
 run(cmd,m+'-build.log')
 run(['aarch64-linux-gnu-objdump','-d','-C',str(out/(m+'.elf'))],m+'.dis')
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  r=run(['qemu-aarch64-static','-cpu','max',str(out/(m+'.elf'))],m+'.log') if False else subprocess.run(['qemu-aarch64-static','-cpu','max',str(out/(m+'.elf'))],env={**os.environ,'ME1_TIMING_REPEATS':'1'},capture_output=True,text=True,timeout=600)
 (out/(m+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,(m,r.stdout,r.stderr);results.append(r.stdout)
(out/'receipt.json').write_text(json.dumps(dict(task='T2987',source_parent='363a7971',original_hashes=proof['binaries'],inputs={q.name:sha(q) for q in src.iterdir() if q.is_file()},binaries={m:sha(out/(m+'.elf')) for m in ['f4','block']},results=results,units='CNTVCT ticks, not nanoseconds; QEMU functional only'),indent=2))
print('PASS',results)
