"""Directed return/reuse event witnesses, exact-lowering rejection and QEMU checks."""
import copy,itertools,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2357'))
from barriers import apply,DRAW_CURSOR_ADD,digest
from test import fixture

def checks():
    s,i,p,c=fixture();p['version']=2;p['sites']=[dict(id='fixture',role='observe',**p['pairs'][0]['observe'])];del p['pairs']
    out,_=apply(s,i,p,c);assert out.count(b'dmb ish')==1
    bad=copy.deepcopy(p);bad['sites'][0]['role']='unknown'
    try:apply(s,i,bad,c)
    except ValueError:pass
    else:raise AssertionError('role accepted')
    # The only admitted RMW is the exact current draw ADD, not a generic helper allowance.
    raw=bytearray(0x8fd77c);raw[0x8fd777:]=bytes.fromhex('4901442410')
    src=('    // 0x8fd777: ADD [R12+Reg(0)+0x10], RAX\n'+DRAW_CURSOR_ADD+'    // 0x8fd77c: RET\n    ret\n').encode()
    site=dict(id='fixture',role='publish',kind='draw_cursor_add',pc='8fd777',guest_hex='4901442410',non_crossing_16byte=True,lowering=DRAW_CURSOR_ADD)
    plan=dict(version=2,tso=False,sites=[site],assembly_sha256=digest(src),image_sha256=digest(raw),contract_sha256=digest(c))
    out,_=apply(src,raw,plan,c);assert b'dmb ish\n'+DRAW_CURSOR_ADD.encode() in out
    rejects=0
    for old,new in [('bl _recomp_guest_context_v2','bl arbitrary'),('adds x17, x17, x19','subs x17, x17, x19'),('str x17, [x28, x16]','stlr x17, [x28, x16]')]:
        q=copy.deepcopy(plan);ss=src.replace(old.encode(),new.encode());q['assembly_sha256']=digest(ss);q['sites'][0]['lowering']=DRAW_CURSOR_ADD.replace(old,new)
        try:apply(ss,raw,q,c)
        except ValueError:rejects+=1
        else:raise AssertionError(new)
    rows=[]
    # Enumerate externally visible event orders for this local handoff, not all ARM axioms.
    # A ctrl->store edge is retained even in the relaxed model. No uniqueness assumption.
    for name,release,acquire in [('relaxed',False,False),('return_only',True,False),('protected',True,True)]:
        valid=[];hazards=[]
        for order in itertools.permutations(('Cread','Cdone','Rstore','Rload','Pread','Pstore')):
            pos={v:order.index(v) for v in order}
            edges=[('Rstore','Rload'),('Rload','Pstore')]
            if release:edges += [('Cread','Rstore'),('Cdone','Rstore')]
            if acquire:edges += [('Rload','Pread')]
            if all(pos[a]<pos[b] for a,b in edges):
                valid.append(order)
                if pos['Cread']>pos['Pstore'] or pos['Cdone']>pos['Pread']:hazards.append(order)
        assert bool(hazards)==(name!='protected')
        rows.append(dict(mode=name,orders=len(valid),hazards=len(hazards),witness=hazards[0] if hazards else None))
    # Admission and clipped tail are exact integer intervals, separately from ordering.
    n=wrap=padding=0
    for cap in range(1,17):
        for w,r,size in itertools.product(range(cap+1),range(cap+1),range(1,cap+1)):
            start=0 if w==cap else w;end=min(start+size,cap)
            if r==w or r<start or r>end:
                live=set(range(r,w)) if w>=r else set(range(r,cap))|set(range(w))
                assert not live.intersection(range(start,end));n+=1;wrap+=w==cap;padding+=end-start<size
    # Distinct reservations can collide regardless of every memory barrier above.
    collision={'two_producers_read_W':0,'both_admit_start':0,'both_admit_end':1,'barriers_do_not_exclude':True}
    return dict(status='PASS_DIRECTED_LOCAL_ORDER',mutated_ADD_rejections=rejects,orders=rows,admissions=n,wrap=wrap,padding=padding,multiproducer_counterexample=collision,
        limits='Small event-order witness model with explicit edge assumptions, not herd7 or a full ARM axiomatic proof. QEMU functional activation does not expose hardware weak ordering.')

C=r'''
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
_Thread_local unsigned char lift_host_main_context_v2[832];
_Thread_local void *lift_host_active_context_v2;
extern void give_back(void *,uint64_t);
extern uint64_t observe(void *);
struct lane { void *arena; _Atomic uint64_t W,payload,done; };
static struct lane lanes[2];
static void *producer(void *arg) {
 struct lane *s=arg;
 for(uint64_t n=1;n<=50000;n++) {
  while(observe(s->arena)!=n-1){}
  if(atomic_load_explicit(&s->done,memory_order_relaxed)!=n-1)abort();
  atomic_store_explicit(&s->payload,n,memory_order_relaxed);
  atomic_store_explicit(&s->W,n,memory_order_release);
 }
 return 0;
}
static void *consumer(void *arg) {
 struct lane *s=arg;
 for(uint64_t n=1;n<=50000;n++) {
  while(atomic_load_explicit(&s->W,memory_order_acquire)!=n){}
  if(atomic_load_explicit(&s->payload,memory_order_relaxed)!=n)abort();
  atomic_store_explicit(&s->done,n,memory_order_relaxed);
  give_back(s->arena,1);
 }
 return 0;
}
int main(void) {
 pthread_t t[4];
 for(int k=0;k<2;k++) {
  lanes[k].arena=calloc(1,0x2748000);if(!lanes[k].arena)return 2;
  if(pthread_create(&t[2*k],0,producer,&lanes[k])||pthread_create(&t[2*k+1],0,consumer,&lanes[k]))return 3;
 }
 for(int k=0;k<4;k++)if(pthread_join(t[k],0))return 4;
 for(int k=0;k<2;k++)if(observe(lanes[k].arena)!=50000)return 5;
 puts("PASS 2 independent lanes x 50000 completion/R/reuse; 4 threads; exact ADD+TLS helper");
 return 0;
}
'''

def bank(root,out):
    b=Path('/tmp/me1-build/t2380');b.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    result=checks();results=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    result['tested_commit']=commit;result['git_sources']={}
    for relative in ['runtime/bare/guest_context.S','runtime/bare/guest_context_abi.h','scripts/t2380/test.py','scripts/t2380/compose.py','scripts/t2357/barriers.py','scripts/t2357/test.py']:
        blob=subprocess.check_output(['git','show',commit+':'+relative],cwd=root)
        actual=(root/relative).read_bytes()
        if relative.startswith('runtime/'):
            (b/Path(relative).name).write_bytes(blob)
            assert (b/Path(relative).name).read_bytes()==blob
        else:
            assert actual==blob,relative
        result['git_sources'][relative]=dict(blob_sha256=digest(blob),working_sha256=digest(actual),compiled_from='Git blob snapshot' if relative.startswith('runtime/') else 'working bytes equal Git blob')
    for protected in (False,True):
        tag='protected' if protected else 'relaxed'
        asm='''.text
.global give_back
give_back:
    stp x19, x28, [sp, #-32]!
    str x30, [sp, #16]
    mov x28, x0
    mov x19, x1
    movz x12, #0x77a8
    movk x12, #0x274, lsl #16
    // 0x8fd777: ADD [R12+Reg(0)+0x10], RAX
'''+DRAW_CURSOR_ADD+'''    // 0x8fd77c: bank return epilogue
    ldr x30, [sp, #16]
    ldp x19, x28, [sp], #32
    ret
.global observe
observe:
    stp x19, x28, [sp, #-16]!
    mov x28, x0
    // 0x8fddb1: MOV RAX, [RIP+0x1e49a00]
    movz x16, #0x77b8, lsl #0
    movk x16, #0x274, lsl #16
    ldr x19, [x28, x16]
    // 0x8fddb8: bank observe epilogue
    mov x0, x19
    ldp x19, x28, [sp], #16
    ret
.section .note.GNU-stack,"",%progbits
'''
        if protected:
            from compose import body
            image=bytearray(0x8fddc0)
            image[0x8fd777:0x8fd77c]=bytes.fromhex('4901442410')
            image[0x8fddb1:0x8fddb8]=bytes.fromhex('488b05009ae401')
            c=json.loads(fixture()[3]);c['pairs']=['return','reuse'];cb=json.dumps(c).encode()
            sites=[]
            for id,role,pc,raw in [('return','publish',0x8fd777,'4901442410'),('reuse','observe',0x8fddb1,'488b05009ae401')]:
                sites.append(dict(id=id,role=role,pc=hex(pc),guest_hex=raw,non_crossing_16byte=True,lowering=body(asm,pc),**({'kind':'draw_cursor_add'} if role=='publish' else {})))
            plan=dict(version=2,tso=False,sites=sites,assembly_sha256=digest(asm.encode()),image_sha256=digest(image),contract_sha256=digest(cb))
            transformed,receipt=apply(asm.encode(),image,plan,cb);asm=transformed.decode()
            (out/'bank-transform.json').write_text(json.dumps(receipt,indent=2)+'\n')
        (b/(tag+'.S')).write_text(asm);(b/'bank.c').write_text(C)
        inputs=[b/'bank.c',b/(tag+'.S'),b/'guest_context.S',b/'guest_context_abi.h']
        hashes={str(p):digest(p.read_bytes()) for p in inputs}
        binary=out/tag
        cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread',str(b/'bank.c'),str(b/(tag+'.S')),str(b/'guest_context.S'),'-o',str(binary)]
        subprocess.run(cmd,check=True,capture_output=True,timeout=60)
        proc=subprocess.run(['qemu-aarch64-static','-cpu','max',str(binary)],capture_output=True,text=True,timeout=60,check=True)
        assert 'PASS 2 independent lanes' in proc.stdout
        dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(binary)],text=True)
        selected=[]
        for fn in ('give_back','observe','_recomp_guest_context_v2'):
            at=dis.index('<'+fn+'>:');selected.append(dis[at:dis.index('\n\n',at)])
        assert sum(x.count('dmb\tish') for x in selected)==(2 if protected else 0)
        (out/(tag+'.dis')).write_text('\n'.join(selected))
        assert all(digest(Path(p).read_bytes())==v for p,v in hashes.items())
        results.append(dict(mode=tag,command=cmd,sources_before_after=hashes,binary_sha256=digest(binary.read_bytes()),stdout=proc.stdout))
    result['QEMU']=results
    (out/'bank.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS directed witnesses + QEMU exact ADD 200000 handoffs total')

if __name__=='__main__':
    if len(sys.argv)==3:bank(Path(sys.argv[1]),Path(sys.argv[2]))
    else:print(json.dumps(checks(),indent=2))
