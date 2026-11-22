"""Execute integer/FP side-flag producers through actual lowering, beyond the fixed gates."""
import argparse,json,subprocess,struct,re,collections,hashlib,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--lifter',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
cases=[]
def add(name,code,mask=0x8d5,width=64,shift=None):cases.append(dict(Name=name,Code=code,mask=mask,width=width,shift=shift))
for prefix,width in [('',8),('66',16),('',32),('48',64)]:
    for name,op in [('add',0x00),('or',0x08),('adc',0x10),('sbb',0x18),('and',0x20),('sub',0x28),('xor',0x30),('cmp',0x38)]:
        opcode=op+(0 if width==8 else 1);add(f'{name}{width}',prefix+f'{opcode:02x}'+'d8',0x8c5 if name in ('and','or','xor') else 0x8d5,width)
    add('test'+str(width),prefix+('84' if width==8 else '85')+'d8',0x8c5,width)
    for name,group in [('inc',0),('dec',1)]:add(name+str(width),prefix+('fe' if width==8 else 'ff')+f'{0xc0+group*8:02x}',width=width)
    add('neg'+str(width),prefix+('f6' if width==8 else 'f7')+'d8',width=width)
    for name,group in [('shl',4),('shr',5),('sar',7),('rol',0),('ror',1),('rcl',2),('rcr',3)]:
        for variable in [False,True]:
            opcode=('d2' if variable else 'd0') if width==8 else ('d3' if variable else 'd1')
            add(name+str(width)+('cl' if variable else '1'),prefix+opcode+f'{0xc0+group*8:02x}',0x8d5,width,{'op':name,'variable':variable})
    for name,opcode in [('xadd','c0' if width==8 else 'c1'),('cmpxchg','b0' if width==8 else 'b1')]:
        add(name+str(width),prefix+'0f'+opcode+'d8',width=width)
        add('mem_'+name+str(width),'f0'+prefix+'0f'+opcode+'1f',width=width)
    for name,op in [('add',0x00),('or',0x08),('adc',0x10),('sbb',0x18),('and',0x20),('sub',0x28),('xor',0x30)]:
        add('lock_'+name+str(width),'f0'+prefix+f'{op+(0 if width==8 else 1):02x}'+'1f',0x8c5 if name in ('and','or','xor') else 0x8d5,width)
    for name,group in [('inc',0),('dec',1),('neg',3)]:add('lock_'+name+str(width),'f0'+prefix+('fe' if width==8 else 'ff')+f'{7+group*8:02x}' if name!='neg' else 'f0'+prefix+('f6' if width==8 else 'f7')+'1f',width=width)
for prefix,width in [('66',16),('',32),('48',64)]:
    for name,op in [('shld','a4'),('shrd','ac')]:add(name+str(width),prefix+'0f'+op+'d801',0x8c5,width)
    add('popcnt'+str(width),'f3'+prefix+'0fb8c3',width=width)
for name,code in [('scasb','ae'),('scasw','66af'),('scasd','af'),('scasq','48af'),('cmpsb','a6'),('cmpsw','66a7'),('cmpsd','a7'),('cmpsq','48a7'),('sahf','9e'),('lahf_roundtrip','9f31db9e'),('push_roundtrip','9c58485331539d')]:
    # PUSHFQ -> POP RAX -> PUSH RAX -> POPFQ, with no unbalanced host stack.
    if name=='push_roundtrip':code='9c58509d'
    add(name,code)
add('ptest','660f3817c1')
# Directed operand/consumer forms requested by independent review.
for prefix,width in [('',8),('66',16),('',32),('48',64)]:
 for name,group in [('add',0),('adc',2),('sbb',3),('sub',5),('cmp',7)]:
  imm='7f' if width==8 else ('7f00' if width==16 else '7f000000')
  opcode='80' if width==8 else '81'
  add('imm_'+name+str(width),prefix+opcode+f'{0xc0+group*8:02x}'+imm,width=width)
  add('mem_'+name+str(width),prefix+f'{[0,0,0x10,0x18,0,0x28,0,0x38][group]+(0 if width==8 else 1):02x}'+'1f',width=width)
 for name,op in [('or',8),('and',32),('xor',48)]:add('mem_'+name+str(width),prefix+f'{op+(0 if width==8 else 1):02x}'+'1f',0x8c5,width)
for name,code in [('add_ah_bh','00fc'),('sub_ch_dh','28f5'),('cmp_ah_dh','38f4'),('add64_large_imm','4881c0ffffff7f'),('adc64_large_imm','4881d0ffffff7f')]:add(name,code)
for name,code in [('comiss','0f2fc1'),('fcomi','d9e8d9eedbf1'),('fucomi','d9e8d9eedbe9'),('fcmovp','d9eed9e8dad9dd1f'),('fcmovnp','d9eed9e8dbd9dd1f'),('cmovp_mem16','660f4a07'),('cmovnp_mem16','660f4b07'),('cmovp_mem64','480f4a07'),('cmovnp_mem64','480f4b07'),('setp_mem','0f9a07'),('setnp_mem','0f9b07')]:
 add(name,code)
 cases[-1]['observe_memory']=name.startswith(('fcmov','set'));cases[-1]['observe_rax']=name.startswith('cmov')

for name,code in [('comiss_mem','0f2f07'),('comisd_mem','660f2f07'),('fcomi_mem','d9eedd07dbf1'),('fucomi_mem','d9eedd07dbe9')]:add(name,code)
for c in cases:
    if c['Name'].startswith(('mem_','lock_')):c['observe_memory']=True
    if c['Name']=='add_ah_bh':c['observe_rax']=True
    if c['Name'].startswith(('rol','ror','rcl','rcr')):c['mask']=0x8d5
# Snapshot exact build inputs before invoking any tool.
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[Path(__file__).resolve(),root/'tools/lifter-cpu/flags_emit.go.txt',root/'tools/difftest/flags/producer.c',root/'tools/rewrite_flagm2.py']
inputs += [root/'runtime/bare'/n for n in ['guest_context.c','guest_context.S','guest_context.h']]
inputs += sorted(a.lifter.resolve().rglob('*.go'))
inputs += [a.lifter.resolve()/'go.mod',a.lifter.resolve()/'go.sum']
before={str(p):digest(p) for p in inputs}
payload=json.dumps(cases).encode()
emitter=a.lifter.resolve()/'cmd/me1-flag-producers';emitter.mkdir(exist_ok=True)
(emitter/'main.go').write_bytes((root/'tools/lifter-cpu/flags_emit.go.txt').read_bytes())
proc=subprocess.run(['go','run','./cmd/me1-flag-producers'],cwd=a.lifter,input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
(out/'emitter-stderr.txt').write_bytes(proc.stderr)
if proc.returncode:raise RuntimeError('producer emitter failed')
emitted=json.loads(proc.stdout);(out/'emitted.json').write_bytes(proc.stdout);(out/'cases.json').write_bytes(payload)
head=['#define CASE_COUNT '+str(len(cases)),'static const struct {unsigned size;unsigned char bytes[32];} cases[]={']
for c in cases:
    b=bytes.fromhex(c['Code']);head.append('{'+str(len(b))+',{'+','.join(hex(x) for x in b)+'}},')
head+=['};'];(out/'cases.h').write_text('\n'.join(head))
asm=['.text'];functions=[]
for i,c in enumerate(emitted):
    name='_fn_0x%x'%(0x1000+i*0x100);functions.append(name);asm+=['.global '+name,name+':','    sub sp,sp,#176','    str x3,[sp,#160]']
    for r in range(19,31,2):asm.append(f'    stp x{r},x{r+1},[sp,#{(r-19)*8}]')
    for r in range(8,16,2):asm.append(f'    stp d{r},d{r+1},[sp,#{96+(r-8)*8}]')
    asm+=['    mov x19,x0','    mov x20,x1','    mov x21,x2','    mov x22,x2','    mov x24,x3','    add x23,x3,#16','    add x26,x3,#4080','    mov x28,#0','    mov x27,#0x1234','    movi v0.16b,#0','    movi v1.16b,#255','    ubfx x5,x4,#7,#1','    lsl x5,x5,#31','    ubfx x6,x4,#6,#1','    orr x5,x5,x6,lsl #30','    and x6,x4,#1','    eor x6,x6,#1','    orr x5,x5,x6,lsl #29','    ubfx x6,x4,#11,#1','    orr x5,x5,x6,lsl #28','    msr nzcv,x5']
    asm += [re.sub(r'\bL_',f'L_p{i}_',line) for line in c['Lines']]
    asm+=['    ldr x16,[sp,#160]','    str x19,[x16,#4080]','    mrs x7,nzcv','    str x30,[sp,#-16]!','    bl _recomp_guest_context_v2','    ldr x30,[sp],#16','    ubfx x0,x7,#29,#1','    eor x0,x0,#1','    ubfx x1,x7,#31,#1','    orr x0,x0,x1,lsl #7','    ubfx x1,x7,#30,#1','    orr x0,x0,x1,lsl #6','    ubfx x1,x7,#28,#1','    orr x0,x0,x1,lsl #11','    ldrb w1,[x16,#0x9c]','    orr x0,x0,x1,lsl #2','    ldrb w1,[x16,#0x9d]','    orr x0,x0,x1,lsl #4']
    for r in range(8,16,2):asm.append(f'    ldp d{r},d{r+1},[sp,#{96+(r-8)*8}]')
    for r in range(19,31,2):asm.append(f'    ldp x{r},x{r+1},[sp,#{(r-19)*8}]')
    asm+=['    add sp,sp,#176','    ret']
asm+=['.data','.global pfof_functions','pfof_functions:']+['    .quad '+name for name in functions]
text='\n'.join(asm)+'\n';(out/'emitted.s').write_text(text)
sys.path.insert(0,str(root/'tools'));from rewrite_flagm2 import rewrite
stats=collections.Counter();problems=[];text=rewrite(text,'emitted.s',stats,problems,{})
assert not problems,problems;(out/'rewritten.s').write_text(text)
def run(args,log):
    r=subprocess.run(list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT);log.write_bytes(r.stdout)
    if r.returncode:raise RuntimeError(str(log))
def unix(path):s=path.resolve().as_posix();return '/mnt/'+s[0].lower()+s[2:]
src=root/'tools/difftest/flags/producer.c'
run(['C:/Program Files/LLVM/bin/clang.exe','-O1','-w','-I'+str(out),src,'-o',out/'native.exe'],out/'native-build.txt')
run([out/'native.exe',out/'native.bin'],out/'native-run.txt')
run(['wsl','-e','aarch64-linux-gnu-gcc','-static','-O1','-march=armv8.5-a','-I'+unix(out),'-I'+unix(root/'runtime/bare'),unix(src),unix(out/'rewritten.s'),unix(root/'runtime/bare/guest_context.c'),unix(root/'runtime/bare/guest_context.S'),'-o',unix(out/'arm.elf')],out/'arm-build.txt')
run(['wsl','-e','qemu-aarch64-static','-cpu','max',unix(out/'arm.elf'),unix(out/'arm.bin')],out/'arm-run.txt')
native=(out/'native.bin').read_bytes();arm=(out/'arm.bin').read_bytes();assert len(native)==len(arm)==len(cases)*16*32
rows=[]
for i,c in enumerate(cases):
    for trial in range(16):
        n,nt,nf,nmem,nrax=struct.unpack_from('<IIQQQ',native,(i*16+trial)*32);k,kt,af,amem,arax=struct.unpack_from('<IIQQQ',arm,(i*16+trial)*32);assert (n,nt)==(k,kt)==(i,trial)
        mask=c['mask'];shift=c['shift']
        if shift:
            count=[0,1,7,8,15,16,31,63][trial%8] if shift['variable'] else 1
            count &=63 if c['width']==64 else 31
            rotate=shift['op'] in ('rol','ror','rcl','rcr')
            if shift['op'] in ('rcl','rcr') and c['width']<32:count%=c['width']+1
            if count:
                if count!=1:mask&=~0x800
                if not rotate:
                    mask&=~0x10
                    if shift['op'] in ('shl','shr') and count>=c['width']:mask&=~1
        delta=(nf^af)&mask
        if c.get('observe_memory') and nmem!=amem:rows.append({'case':c['Name'],'trial':trial,'memory_x86':hex(nmem),'memory_arm':hex(amem)})
        if c.get('observe_rax') and nrax!=arax:rows.append({'case':c['Name'],'trial':trial,'rax_x86':hex(nrax),'rax_arm':hex(arax)})
        if delta:rows.append({'case':c['Name'],'trial':trial,'x86':hex(nf),'arm':hex(af),'mask':hex(mask),'difference':hex(delta)})
report={'status':'FAIL' if rows else 'PASS','cases':len(cases),'trials':16,'checks':len(cases)*16,'differences':rows,'scope':'defined flags; register/memory/atomic/string, count-zero and independent PF/AF inputs','rewrite':dict(stats)}
assert all(digest(Path(p))==v for p,v in before.items()),'build inputs changed during run'
report['inputs_sha256']=before
report['artifacts_sha256']={p.name:digest(p) for p in out.iterdir() if p.is_file()}
report['commands']='native clang -O1; aarch64-linux-gnu-gcc -static -O1 -march=armv8.5-a; qemu-aarch64-static -cpu max; see build/run logs'
(out/'results.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],'cases',len(cases),'checks',report['checks'],'differences',len(rows));sys.exit(bool(rows))
