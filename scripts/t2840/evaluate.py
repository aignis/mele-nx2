"""Offline #39 decision from existing T2816 samples and exact ELF; never runs a bank."""
from pathlib import Path
import collections, hashlib, json, re, struct, subprocess

W = Path(__file__).resolve().parents[2]
R = Path('V:/masseffect/me1-sw2')
O = R/'out/t2840'
O.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):
    return subprocess.check_output(['git', '-C', str(W), *args], stderr=subprocess.DEVNULL).decode()
def read(p):
    return json.loads(Path(p).read_text())

identity = read(W/'metadata/tasks/T2816/identity.json')
elf = R/'out/t2814/control/thor.elf'
assert sha(elf) == identity['binary']['sha256']
data = elf.read_bytes()
assert data[:6] == b'\x7fELF\x02\x01'
shoff = struct.unpack_from('<Q', data, 40)[0]
shsize, shnum = struct.unpack_from('<HH', data, 58)
sections = [struct.unpack_from('<IIQQQQIIQQ', data, shoff+i*shsize) for i in range(shnum)]
symbols = {}
for sec in sections:
    if sec[1] != 2:
        continue
    st = sections[sec[6]]
    strings = data[st[4]:st[4]+st[5]]
    for offset in range(sec[4], sec[4]+sec[5], sec[9]):
        name, info, other, index, value, size = struct.unpack_from('<IBBHQQ', data, offset)
        label = strings[name:strings.find(b'\0', name)].decode()
        if label in ['recomp_dispatch_rows', 'recomp_dispatch_count', 'recomp_indirect_cache',
                     'recomp_lookup_guest', '_recomp_indirect_call', '_recomp_indirect_jump']:
            symbols[label] = dict(address=value, size=size, section=index)
assert len(symbols) == 6
rows = symbols['recomp_dispatch_rows']
section = sections[rows['section']]
maps = (R/'out/t2814/profile/maps-before.txt').read_text()
readonly_mapping = any(int(a,16) <= rows['address'] and rows['address']+rows['size'] <= int(b,16)
    and 'w' not in flags for a,b,flags in re.findall(r'^([0-9a-f]+)-([0-9a-f]+) ([-rwxp]+)', maps, re.M))
assert readonly_mapping, 'Actual captured mapping must protect the complete immutable table'
offset = section[4]+rows['address']-section[3]
table = list(struct.iter_unpack('<QQ', data[offset:offset+rows['size']]))
assert rows['size'] % 16 == 0 and len(table) == 75320
assert all(a[0] < b[0] for a,b in zip(table, table[1:]))
assert all(target for key,target in table)
assert symbols['recomp_indirect_cache']['size'] == 131072

profile = R/'out/t2814/profile'
pc_text = (profile/'pc-samples.txt').read_text()
assert pc_text.count('\nsample:\n') == 9559
assert 'Samples lost: 0.' in (profile/'perf.stderr').read_text()
counts = collections.Counter()
for block in pc_text.split('sample:\n')[1:]:
    pc = re.search(r'vaddr_in_file: ([0-9a-f]+)', block)
    name = re.search(r'  symbol: (.+)', block)
    if pc and name and name[1] in symbols:
        counts[name[1], int(pc[1],16)] += 1
disassembly = {}
instructions = {}
for name in ['_recomp_indirect_call', '_recomp_indirect_jump', 'recomp_lookup_guest']:
    text = subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-objdump',
        '-d', '--disassemble='+name, '/mnt/v/masseffect/me1-sw2/out/t2814/control/thor.elf']).decode()
    (O/(name+'.disasm')).write_text(text)
    disassembly[name] = sha(O/(name+'.disasm'))
    instructions.update({int(a,16): (mn, op.strip()) for a,mn,op in
        re.findall(r'^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\S+)\s*(.*)$',text,re.M)})
totals = {name:sum(n for (s,pc),n in counts.items() if s==name) for name in disassembly}
assert totals == {'_recomp_indirect_call':525, '_recomp_indirect_jump':47, 'recomp_lookup_guest':75}
recheck = []
for (name,pc),n in counts.items():
    if instructions.get(pc) == ('ldr','x3, [x1]') and instructions.get(pc-4) == ('dmb','ishld'):
        recheck.append(dict(symbol=name,pc=hex(pc),samples=n))
assert sum(x['samples'] for x in recheck) == 242
prior = read(R/'out/t1086/decision.json')
assert prior['candidate']['status']=='COMPLETE'
historical_code = """from pathlib import Path
import json,hashlib
b=Path('/home/icasula/e3-t805-indirect75/out/t793')
names=['delivery.json','abi-results.json','counters-exact/result.json','switch/table-preservation.json']
print(json.dumps({n:dict(sha256=hashlib.sha256((b/n).read_bytes()).hexdigest(),content=json.loads((b/n).read_text())) for n in names}))
"""
historical = json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',historical_code]))
assert historical['abi-results.json']['sha256']=='529fa464f1e6a1b2ac097fc2b1243de99db8867f122aaed65bf2e9e0b08aa278'
assert all(c['rc']==0 for c in historical['abi-results.json']['content'])
assert len(historical['counters-exact/result.json']['content']['cases'])==8
assert historical['switch/table-preservation.json']['content']['entries_unchanged']
(O/'prior-t793.json').write_text(json.dumps(historical,indent=2)+'\n')
switch = R/'out/t2643/switch.elf'
assert sha(switch)=='a7560d92cb6b665c592f2e8fb32ad5c32f91a46b4c6bff2f3d6ed299dd8ddd89'
switch_asm=subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-objdump','-d',
    '--disassemble=_recomp_indirect_call','/mnt/v/masseffect/me1-sw2/out/t2643/switch.elf']).decode()
assert 'dmb\tishld' in switch_asm and 'ldar\tx2' in switch_asm and 'ldr\tx3, [x1]' in switch_asm
(O/'switch-indirect-call.disasm').write_text(switch_asm)
report = dict(task='T2840',status='JUSTIFIED_FOR_PORT_NOT_IMPLEMENTED',milestone=144,
    base_commit=git('rev-parse','HEAD').strip(),reference=identity,
    ranking=dict(total_samples=9559,self_samples=totals,second_sequence_load=recheck,
        second_sequence_load_percent_all=100*242/9559,
        indirect_bridge_percent_all=100*(525+47)/9559,
        lookup_percent_all=100*75/9559),
    switch_reference=dict(sha256=sha(switch),same_sequence_recheck=True,disasm_sha256=sha(O/'switch-indirect-call.disasm')),
    historical_evidence=historical,
    existing_table=dict(rows=len(table),bytes=rows['size'],strictly_sorted=True,all_targets_nonzero=True,
        elf_section_writable=bool(section[2]&1),captured_mapping_readonly=readonly_mapping,cache_bytes=131072),
    candidate=dict(name='Port immutable-row shared cache from T793/T805b onto accepted T2592',
        prior_commits=['87e1a543ca910144f95c03ba0faeb044d257ce5b','23d5be4f9b72d1ae416fb2052b294827f1866c82'],
        changes=['4096 aligned atomic row pointers (32768 bytes), same target hash and slow fallback.',
            'Acquire-load pointer, validate immutable guest key, load immutable target; remove reader sequence recheck and DMB ISHLD.',
            'Slow lookup publishes exact sealed-table row with release store; preserve lookup return ABI and null behavior.',
            'Port only dispatch_guest.S and generated-lookup transformation; retain current preemptive TLS bypass, quota, diagnostics, context and counters.'],
        avoidable='Second sequence validation and reader barrier, writer exclusive loop/full barrier; 98304 fewer cache bytes.',
        equivalence_argument='Each acquire observes null or one complete permanent row. Collision/replacement can produce a miss or the same exact-key target, never a mixed pair. No row mutation/free; racing release writers need no sequence/ABA protocol.',
        not_per_site=True,not_wrapper_pilot=True),
    rejected_alternatives=dict(counter='OFF path already skips per-thread counter increment in linked lookup; no unconditional global increment remains.',
        hash=dict(prior_commit='bd2ec70231bc7a0dbfdda8c8d2020e6524f189b8',decision=prior,
            reason='Historical pilot did not select native candidate or certify identical work; only 75/9559 current self samples in lookup. Do not repeat this bank or combine with cache.'),
        per_site='Current profile has no callsite/target or miss distribution; defer corpus-wide site regeneration until shared-row candidate measured.'),
    gates=[
        'Use prior T793/T805b and indirect acceptance fixtures; historical source/fixtures are reusable, historical PASS is not certification of the port.',
        'Prove all 75320 immutable rows and exact guest->target mapping preserved on Thor and Switch; full-domain membership/null equivalence, boundary/absent/high/unaligned RIP and host/external routes.',
        'Mixed bridge/lookup objects must fail closed via row-cache alias/link contract; verify selected objects, source receipts and final ELF identities.',
        'QEMU CALL/JMP hit/miss/collision, zero/null host/external, recursion/callbacks, full GPR/NZCV/SP/LR/RSP and SIMD/FP/context state; current TLS quota/preemptive and diagnostics gating.',
        'Publication stress and ARM64 memory-model argument for same-slot writers; no LSE2 pair-atomic assumption; no reclamation, mutable row, or unvalidated pointer.',
        'Full corpus QEMU gate (466 objects), not only directed fixtures; preserve baseline artifacts and report inherited provenance limits.',
        'Only after port gates: eight alternating OFF/ON Thor pairs with same restore/view, diagnostic OFF, clocks/DVFS, dispersion and principal/draw-submit costs; gain above noise.',
        'Physical validation on F4-V1+T2592 after accepted CPU evidence; Thor does not certify Switch CP/GPU/FPS.'
    ],
    limits=['Self PC samples are not cycles or hit/miss counts; skid and stalls prevent attributing exact barrier latency.',
        '242 samples (2.532% of main CPU samples) identify the second-load locus, not an expected 2.532% speedup.',
        'No new compilation, QEMU, Thor session, NRO or production modification in this task.',
        'Legacy T793/T805b preemptive/quota code is older; copying their full files would regress accepted semantics.',
        'T2816 is corrected Linux reference; source/ABI/layout parity with selected Switch dispatch objects remains a port gate.'],
    evidence={str(p.relative_to(R)):sha(p) for p in [elf,profile/'pc-samples.txt',profile/'self-report.csv',
        profile/'perf.stderr',profile/'maps-before.txt',R/'out/t1086/decision.json']},disassembly=disassembly,
    hot_pcs=[dict(symbol=s,pc=hex(pc),samples=n,instruction=instructions.get(pc)) for (s,pc),n in counts.most_common(18)])
out=W/'metadata/tasks/T2840/evaluation.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2)+'\n')
(O/'evaluation.json').write_bytes(out.read_bytes())
print(json.dumps(dict(status=report['status'],self_samples=totals,second_sequence_load_samples=242,
    second_sequence_load_percent_all=100*242/9559,rows=len(table))))
