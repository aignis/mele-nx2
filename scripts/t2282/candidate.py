"""Read-only incremental F2 ISA input identities and executable section binding."""
import datetime
import hashlib
import importlib.util
import json
import re
import struct
from pathlib import Path

R = Path('/mnt/v/masseffect/me1-sw2')
B = R / 'out/t2181-f2'
O = R / 'out/t2271-bindings'
E = O / 'isa-evidence-t2282'
TOOLS = Path(__file__).resolve().parent.parent / 't2041'


def module(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / (name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


readelf = module('elf').read
members = module('archive').members
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(p.read_text())
put = lambda name, data: (E / name).write_text(json.dumps(data, indent=2) + '\n')


def main():
    E.mkdir(exist_ok=True)
    v = load(O / 'verification.json')
    assert v['link']=='PASS' and v['check_nro']=='PASS_STRUCTURAL'
    assert v['artifacts']['F2-bindings5219-ME1.nro']['sha256']=='b32aaa39612f6e1286f363a0d05f18dd31e71a91c81075ef496e88c60b0e100b'
    artifacts = {name: sha(O / name) for name in v['artifacts']}
    assert all(artifacts[n] == x['sha256'] for n, x in v['artifacts'].items())
    parent = load(B / 'isa-t2176.json')
    assert parent['status'] == 'PASS_ISA_ONLY'
    assert all(sha(B / n) == h for n, h in parent['artifacts'].items())
    delta = load(B / 'isa-evidence-t2176/input-delta.json')
    assert sha(B / 'isa-evidence-t2176/input-delta.json') == parent['proof_sha256']['input-delta.json']
    expected = {x['path']: x['sha256'] for x in delta['inputs']}
    maps = [(p.read_text().splitlines()) for p in (B / 'F2-sinBucket-ME1.map', O / 'F2-bindings5219-ME1.map')]
    loads = [[line[5:].strip() for line in lines if line.startswith('LOAD ')] for lines in maps]
    assert len(loads[0])==554 and len(loads[1])==554
    index=load(O/'link-index.json')['inputs']
    assert set(index)<=set(loads[1])-{'linker stubs'}
    omitted_from_index=(set(loads[1])-{'linker stubs'})-set(index)
    assert omitted_from_index<=set(expected),omitted_from_index-set(expected)
    assert set(expected)==set(loads[0])-{'linker stubs'}
    byname={}
    for path in expected:byname.setdefault(Path(path).name,[]).append(path)
    rows=[];changed=[];seen=set();matched=set();ordered=[]
    for after in loads[1]:
        if after=='linker stubs':continue
        if after in seen:continue
        seen.add(after)
        before=after if after in expected else None
        if before is None:
            name=Path(after).name
            choices=byname.get(name,[])
            if 'libvideocore' in name:choices=[p for p in expected if 'libvideocore' in Path(p).name]
            assert len(choices)<=1,(after,choices)
            if choices:before=choices[0]
        if before is not None:
            assert sha(Path(before))==expected[before];matched.add(before)
        else:assert Path(after).name in {'lift_trace_capture_switch.o','lift_trace_capture.o','lift_runtime_trace_thread_wrap.o','lift_runtime_trace_sink.o'},after
        actual=sha(Path(after));assert actual==index.get(after,expected.get(before))
        row=dict(baseline=before,path=after,baseline_sha256=expected.get(before),sha256=actual,equal=before is not None and actual==expected[before],added=before is None)
        if after.endswith('.a') and (not row['equal'] or 'libvideocore' in after):
            old, new = members(before), members(after)
            assert set(old) == set(new), 'Archive member additions/removals require review'
            row['members'] = []
            for name in new:
                same = old[name] == new[name]
                row['members'].append(dict(member=name, sha256=hashlib.sha256(new[name]).hexdigest(),
                                           baseline_sha256=hashlib.sha256(old[name]).hexdigest(), equal=same))
                if not same:
                    dest = E / 'changed-objects' / name
                    dest.parent.mkdir(exist_ok=True)
                    dest.write_bytes(new[name])
                    changed.append(dict(path=str(dest), owner=after + '(' + name + ')',
                                        sha256=sha(dest), member=name))
        elif not row['equal']:
            assert after.endswith('.o'), 'Changed script requires separate review'
            changed.append(dict(path=after, owner=after, sha256=actual))
        rows.append(row)
    assert matched==set(expected),set(expected)-matched
    assert not any(r['added'] for r in rows)
    assert all(r['equal'] for r in rows if not 'members' in r), 'runtime/corpus/support changed'
    objects=load(O/'objects.json')['objects']; assert len(objects)==4
    assert {x['member'] for x in changed} < {x['member'] for x in objects}
    assert len(changed)==3
    for x in objects:
        assert sha(Path(x['path']))==x['sha256']
        assert sha(Path(x['receipt']))==x['receipt_sha256']
        if not any(c['member']==x['member'] for c in changed):
            owner=next(r['path'] for r in rows if 'members' in r)
            changed.append(dict(path=x['path'],owner=owner+'('+x['member']+')',sha256=x['sha256'],member=x['member'],equal_to_baseline=True))
        assert next(c for c in changed if c['member']==x['member'])['sha256']==x['sha256']
    archives=[r for r in rows if 'members' in r]; assert len(archives)==1
    assert len(archives[0]['members'])==187 and sum(x['equal'] for x in archives[0]['members'])==184
    assert sha(R/v['renderer']['path'])==v['renderer']['sha256']
    put('input-delta.json', dict(ordered_LOAD_count=554, inputs=rows, changed_objects=changed,index_omissions_inherited_by_exact_hash=sorted(omitted_from_index)))
    b, secs, syms, ph = readelf(O / 'F2-bindings5219-ME1-nx2.elf')
    start = next(i for i, line in enumerate(maps[1]) if 'Linker script and memory map' in line)
    kept, dropped = [], []
    section = ''
    for i, line in enumerate(maps[1]):
        m = re.match(r'^ (\.[^\s]+)(?:\s|$)', line)
        if m:
            section = m[1]
        m = re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$', line)
        if m:
            (kept if i >= start else dropped).append((section, int(m[1], 16), int(m[2], 16), m[3]))
    reports = []
    for item in changed:
        _, os, _, _ = readelf(Path(item['path']))
        spans = []
        for section, addr, size, owner in kept:
            if owner != item['owner'] or not size:
                continue
            s = os.get(section)
            if not s or not s[2] & 4:
                continue
            assert size == s[5], (item['owner'], section, size, s[5])
            assert any(p[0] == 1 and p[1] & 1 and p[3] <= addr and addr + size <= p[3] + p[5] for p in ph)
            spans.append(dict(section=section, address=hex(addr), bytes=size))
        allx = {n for n, s in os.items() if s[2] & 4 and s[5]}
        kx = {x['section'] for x in spans}
        dx = {n for n, addr, size, owner in dropped if owner == item['owner'] and size}
        assert allx <= kx | dx, (item['owner'], allx - kx - dx)
        reports.append(dict(**item, linked_spans=spans, discarded=sorted(allx-kx),
                            all_executable_input_sections_accounted=True))
    put('changed-input-binding.json', reports)
    # Reuse the accepted T2041 segment/NRO/libgcc checks unchanged except artifact names.
    tail = (TOOLS / 'binding_tail.py').read_text()
    tail = tail.replace('F1-runtime-ME1', 'F2-bindings5219-ME1')
    env = dict(Path=Path, struct=struct, R=R, O=O, E=E, b=b, secs=secs, syms=syms, ph=ph,
               put=put, sha=sha, n=(O / 'F2-bindings5219-ME1.nro').read_bytes())
    exec(tail, env)
    put('identity-summary.json', dict(task='T2282', status='IDENTITIES_AND_BINDING_PASS',
         reference_sha256=sha(B/'isa-t2176.json'), artifacts=artifacts, changed_objects=len(changed),
         unchanged_direct_inputs=sum(x['equal'] for x in rows), direct_inputs=len(rows),
         utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    print('IDENTITIES_AND_BINDING_PASS', len(changed), 'selected objects (3 byte-changed, 1 identical)' , flush=True)


if __name__ == '__main__':
    main()
