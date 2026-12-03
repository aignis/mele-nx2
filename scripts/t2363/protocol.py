"""Check guest ring admission algebra; this is not a weak-memory simulator."""
import argparse,hashlib,itertools,json,struct,re,collections
from pathlib import Path

def admit(write, read, size, capacity):
    start = 0 if write == capacity else write
    end = min(start + size, capacity)
    # 8fddc2 (empty), 8fddcb (read < start), 8fdde0 (read > end).
    return (read == write or read < start or read > end), start, end

def pending(write, read, capacity):
    if write >= read:
        return set(range(read, write))
    return set(range(read, capacity)) | set(range(write))

def check(root, out):
    image = (root/'out/wt-yield/out/lift/guest_image.bin').read_bytes()
    assert hashlib.sha256(image).hexdigest() == 'f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
    expected = {
        0x8fdd2a:'c7057c9ae40101000000', 0x8fddb1:'488b05009ae401',
        0x8fddc2:'483b05df99e4017447', 0x8fddcb:'4939c47742',
        0x8fdde0:'4c39f8772d', 0x8fddfb:'488b05b699e401',
        0x8fde02:'483b059f99e4017407', 0x8fde0b:'31c94939c476ce',
        0x8fd777:'4901442410', 0x8fdf6c:'49894500',
        0x8fdf70:'4d897508', 0x8fdf76:'0faef048891d2898e401',
        0x7cdf10:'c3', 0x7cdf70:'8b4708c3', 0x8fe080:'c3',
        0x8fe0e6:'488b5f08', 0x8fe11d:'b810000000',
    }
    for pc, value in expected.items():
        assert image[pc:pc+len(value)//2].hex() == value, hex(pc)
    assert struct.unpack_from('<QQQ',image,0x2248ba0) == (0x7cdf10,0x7cdf20,0x7cdf70)
    assert struct.unpack_from('<QQQ',image,0x2274b18) == (0x8fe080,0x8fe090,0x8fe0e0)
    xrefs = json.loads((out/'xrefs.json').read_text())
    flags = [x for x in xrefs if x['target']=='0x27477b0']
    assert len(flags)==1135 and all(x['op'].startswith('MOV [') for x in flags)
    escapes = [x for x in xrefs if x['op'].startswith('LEA ') and 0x2747790<=int(x['target'],16)<=0x27477c8]
    assert len(escapes)==1 and escapes[0]['pc']=='0x8fd6b2'
    cases = admitted = blocked = wrap = truncated = 0
    for capacity in range(1,33):
        for write, read, size in itertools.product(range(capacity+1),range(capacity+1),range(1,capacity+1)):
            ok,start,end = admit(write,read,size,capacity)
            cases+=1
            if ok:
                admitted+=1
                assert not pending(write,read,capacity).intersection(range(start,end)), (write,read,size,capacity)
                wrap += write==capacity
                truncated += end-start<size
            else:
                blocked+=1
                assert read!=write and start<=read<=end
    # Two producers can read identical cursors and set a plain flag independently.
    a=admit(0,0,1,4);b=admit(0,0,1,4)
    assert a==b==(True,0,1)
    reserve_pcs={int(x['pc'],16) for x in flags if x['op'].endswith(', 0x1')}
    owners=collections.defaultdict(list);edges=[]
    for src in sorted((root/'out/t2354-f41/emitted').glob('code_*/*.s')):
        text=src.read_text();matches=list(re.finditer(r'\.globl _fn_(0x[0-9a-f]+)',text))
        for ix,match in enumerate(matches):
            fn=int(match[1],16)
            body=text[match.end():matches[ix+1].start() if ix+1<len(matches) else len(text)]
            for item in re.findall(r'// 0x([0-9a-f]+):',body):
                pc=int(item,16)
                if pc in reserve_pcs:owners[fn].append(pc)
                if image[pc] in (0xe8,0xe9):
                    edges.append((fn,pc,pc+5+struct.unpack_from('<i',image,pc+1)[0]))
    incoming=collections.defaultdict(list)
    for fn,pc,dst in edges:
        if dst in owners and fn!=dst:
            incoming[dst].append({'caller':hex(fn),'site':hex(pc),'kind':'call' if image[pc]==0xe8 else 'tail_or_jump'})
    rows=[{'function':hex(fn),'reservations':[hex(pc) for pc in sorted(set(pcs))],
           'direct_incoming':incoming[fn],'unresolved_indirect_ownership':True}
          for fn,pcs in sorted(owners.items())]
    (out/'producer-owners.json').write_text(json.dumps(rows,indent=2)+'\n')
    result = {
        'task':'T2363','status':'PASS_CONDITIONAL_SEQUENTIAL_PROTOCOL',
        'guest_bytes_checked':len(expected),'admission_cases':cases,'admitted':admitted,
        'blocked':blocked,'wrapped_admissions':wrap,'truncated_admissions':truncated,
        'reservation_flag_direct_stores':len(flags),'reservation_flag_direct_reads':0,
        'descriptor_LEA_escapes':[x['pc'] for x in escapes],
        'reservation_sites':len(reserve_pcs),'producer_functions':len(rows),'producer_functions_without_direct_incoming':sum(not x['direct_incoming'] for x in rows),
        'two_producer_collision':{'initial_write':0,'initial_read':0,'producer_A_slot':[0,1],'producer_B_slot':[0,1],'reservation_flag_after_both':1},
        'preconditions':['one producer or serialization outside the analyzed enqueue path','consumer owns cursor R and finishes using a slot before returning it','coherent ordered observations of cursor progress'],
        'scope':'Exhaustive integer interval algebra for capacities 1..32 in alignment units, all cursor positions and all sizes 1..capacity; clipped tail stands for padding. This checks overwrite exclusion under stated preconditions, not concurrency or ARM weak memory.',
        'not_proven':['single producer call-tree ownership','weak-memory completion-to-return edge','slot15 dynamic identity'],
    }
    (out/'protocol-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if isinstance(v,(str,int))}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();check(a.root,a.out)
