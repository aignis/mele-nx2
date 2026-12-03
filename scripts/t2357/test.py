"""Synthetic publication/consumption gate, Windows unit checks and Linux QEMU bank."""
from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile
from barriers import apply, digest


def fixture():
    source = b'''.text
.global publish
publish:
    str x1, [x0, #8]
    // 0x10: MOV [RDI], RSI
    str x1, [x0]
    // 0x13: RET
    ret
.global observe
observe:
retry:
    // 0x20: MOV RAX, [RDI]
    ldr x2, [x0]
    // 0x23: CMP RAX, RSI
    cmp x2, x1
    b.ne retry
    ldr x0, [x0, #8]
    ret
.section .note.GNU-stack,"",%progbits
'''
    image = bytearray(64)
    image[16:19] = bytes.fromhex('488937')
    image[32:35] = bytes.fromhex('488b07')
    evidence = json.dumps(dict(status='reviewed', scope='synthetic', pairs=['fixture'],
        producer_consumer_paths='Single producer per slot writes payload then counter; consumer polls counter then payload.',
        ownership_and_reuse='Producer waits for a separate acquire ack before next write; consumer release-acks after checking.',
        observation_controls_payload='Expected counter gates payload load via conditional loop.',
        coverage_limits='Synthetic scalar aligned fields only; no ME1 coverage, 16-byte crossings, ABA or multiproducer proof. QEMU does not model hardware weak-memory outcomes.')).encode()
    plan = dict(version=1, tso=False, assembly_sha256=digest(source), image_sha256=digest(image),
        contract_sha256=digest(evidence), pairs=[dict(id='fixture',
        publish=dict(pc='10', guest_hex='488937', non_crossing_16byte=True, lowering='    str x1, [x0]\n'),
        observe=dict(pc='20', guest_hex='488b07', non_crossing_16byte=True, lowering='    ldr x2, [x0]\n'))])
    return source, bytes(image), plan, evidence


def checks():
    s, i, p, c = fixture()
    out, r = apply(s, i, p, c)
    assert out.count(b'    dmb ish\n') == 2
    assert b'dmb ish\n    str x1, [x0]' in out
    assert b'ldr x2, [x0]\n    // T2357 fixture observe\n    dmb ish\n' in out
    assert out.replace(b'    // T2357 fixture publish\n    dmb ish\n', b'').replace(b'    // T2357 fixture observe\n    dmb ish\n', b'') == s
    rejected = []
    def reject(name, source=s, image=i, plan=None, contract=c):
        try:
            apply(source, image, plan or p, contract)
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name)
    reject('assembly mismatch', source=s+b'\n')
    reject('image mismatch', image=i+b'0')
    reject('contract mismatch', contract=c+b' ')
    for name, change in [('TSO on', lambda q:q.update(tso=True)),
        ('crossing unknown', lambda q:q['pairs'][0]['observe'].update(non_crossing_16byte=False)),
        ('guest bytes', lambda q:q['pairs'][0]['publish'].update(guest_hex='90')),
        ('missing site', lambda q:q['pairs'][0]['observe'].update(pc='21')),
        ('changed lowering', lambda q:q['pairs'][0]['observe'].update(lowering='    ldr w2, [x0]\n')),
        ('empty', lambda q:q.update(pairs=[])),
        ('unreviewed pair', lambda q:q['pairs'][0].update(id='unknown')),
        ('pair injection', lambda q:q['pairs'][0].update(id='fixture\nret')),
        ('duplicate', lambda q:q['pairs'].append(copy.deepcopy(q['pairs'][0])))]:
        q = copy.deepcopy(p); change(q); reject(name, plan=q)
    for name, change in [('indeterminate',lambda q:q.update(status='indeterminate')),
                         ('missing ownership',lambda q:q.update(ownership_and_reuse=''))]:
        q=json.loads(c);change(q);cc=json.dumps(q).encode();pp=copy.deepcopy(p);pp['contract_sha256']=digest(cc)
        reject(name, plan=pp, contract=cc)
    # Even a plan with refreshed hashes cannot admit branches/helpers/vector/atomic lowering.
    for op in ['bl helper', 'b.eq retry', 'ldar x2, [x0]', 'ldr q2, [x0]', 'ldp x2, x3, [x0]']:
        ss=s.replace(b'    ldr x2, [x0]\n', ('    '+op+'\n').encode());pp=copy.deepcopy(p)
        pp['assembly_sha256']=digest(ss);pp['pairs'][0]['observe']['lowering']='    '+op+'\n'
        reject('unsafe '+op, source=ss, plan=pp)
    with tempfile.TemporaryDirectory(prefix='t2357-') as name:
        d=Path(name)
        for file, data in [('source.S',s),('image.bin',i),('plan.json',json.dumps(p).encode()),('contract.json',c)]:
            (d/file).write_bytes(data)
        cmd=[sys.executable,str(Path(__file__).with_name('barriers.py'))]
        for key,file in [('source','source.S'),('image','image.bin'),('plan','plan.json'),('contract','contract.json'),('output','patched.S'),('receipt','receipt.json')]:
            cmd+=['--'+key,str(d/file)]
        subprocess.run(cmd,check=True,capture_output=True)
        assert (d/'patched.S').read_bytes()==out
        assert json.loads((d/'receipt.json').read_text())==r
        assert subprocess.run(cmd,capture_output=True).returncode!=0
        assert (d/'patched.S').read_bytes()==out
        assert (d/'source.S').read_bytes()==s
    return out, dict(status='PASS_SYNTHETIC_GATES', rejected=rejected, receipt=r)


C = r'''
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
struct slot { _Alignas(64) uint64_t flag, payload; _Alignas(64) _Atomic uint64_t ack; };
static struct slot slots[4];
extern void publish(struct slot *, uint64_t);
extern uint64_t observe(struct slot *, uint64_t);
static void *producer(void *arg) {
 struct slot *s=arg;
 for(uint64_t n=1;n<=50000;n++) {
  while(atomic_load_explicit(&s->ack,memory_order_acquire)!=n-1){}
  publish(s,n);
 }
 return 0;
}
static void *consumer(void *arg) {
 struct slot *s=arg;
 for(uint64_t n=1;n<=50000;n++) {
  if(observe(s,n)!=n) abort();
  atomic_store_explicit(&s->ack,n,memory_order_release);
 }
 return 0;
}
int main(void) {
 pthread_t t[8];
 for(int k=0;k<4;k++) {
  if(pthread_create(&t[2*k],0,producer,&slots[k]) || pthread_create(&t[2*k+1],0,consumer,&slots[k])) return 2;
 }
 for(int k=0;k<8;k++) if(pthread_join(t[k],0))return 3;
 puts("PASS 4 pairs x 50000 publications; 8 threads; exact payload and reuse ack");
 return 0;
}
'''


def main():
    out, result = checks()
    if len(sys.argv)>1:
        target=Path(sys.argv[1]);target.mkdir(parents=True,exist_ok=True)
        b=Path('/tmp/me1-build/t2357');b.mkdir(parents=True,exist_ok=True)
        (b/'bank.c').write_text(C)
        commands=[]
        bindings=[]
        script_hashes={str(p):digest(p.read_bytes()) for p in [Path(__file__),Path(__file__).with_name('barriers.py')]}
        for mode, source in [('control',fixture()[0]),('barriers',out)]:
            (b/(mode+'.S')).write_bytes(source)
            cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread',str(b/'bank.c'),str(b/(mode+'.S')),'-o',str(b/mode)]
            compiled={str(p):digest(p.read_bytes()) for p in [b/'bank.c',b/(mode+'.S')]}
            subprocess.run(cmd,check=True,capture_output=True,timeout=60);commands.append(cmd)
            assert all(digest(Path(p).read_bytes())==h for p,h in compiled.items())
            bindings.append(dict(command=cmd,source_sha256_before_after=compiled,object=digest((b/mode).read_bytes()),derivation='bank.c is the exact C literal in committed test.py; ASM from fixture plus sealed barrier transform'))
            cmd=['qemu-aarch64-static','-cpu','max',str(b/mode)]
            r=subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=60);commands.append(cmd)
            result[mode]=dict(stdout=r.stdout.strip(),binary_sha256=digest((b/mode).read_bytes()))
            dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(b/mode)],text=True)
            selected={}
            for name in ['publish','observe']:
                start=dis.index('<'+name+'>:');end=dis.find('\n\n',start)
                selected[name]=dis[start:end]
            assert sum(x.count('dmb\tish') for x in selected.values())==(2 if mode=='barriers' else 0)
            (target/(mode+'.dis')).write_text('\n'.join(selected.values()))
        assert all(digest(Path(p).read_bytes())==h for p,h in script_hashes.items())
        result['bindings']=bindings
        result['toolchains']={tool:subprocess.check_output([tool,'--version'],text=True).splitlines()[0] for tool in ['aarch64-linux-gnu-gcc','qemu-aarch64-static']}
        result['commands']=commands
        result['sources']={p.name:digest(p.read_bytes()) for p in [Path(__file__),Path(__file__).with_name('barriers.py'),b/'bank.c',b/'control.S',b/'barriers.S']}
        result['scope']='Synthetic gate only. No ME1 sites applied; no performance acceptance. QEMU checks activation/publication protocol, not hardware memory-model proof.'
        (target/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS',len(result['rejected']),'rejections; exact insertion/removal identity;'+(' QEMU 400000 publications total' if len(sys.argv)>1 else ' unit only'))


if __name__=='__main__':
    main()
