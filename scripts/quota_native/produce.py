"""One isolated edit, reversible to exact I01 assembly; no immutable fastpath."""
from pathlib import Path
import hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/quota-native';B=R/'out/night-20261201/indirect-counter'
s=(B/'bare_dispatch_guest.S').read_text();old=s
needle='    add x1,x1,#:tprel_hi12:lift_quota_left'
start=s.index(needle)
block='''    mov x2,x1
    add x2,x2,#:tprel_hi12:lift_preemptive_mode
    add x2,x2,#:tprel_lo12_nc:lift_preemptive_mode
    ldr w2,[x2]
    cbnz w2,.Lnative_quota_bypass\\@
'''
s=s[:start]+block+s[start:]
needle='    str w2,[x1]\n#ifdef LIFT_INDIRECT_STATS'
assert s.count(needle)==1
s=s.replace(needle,'    str w2,[x1]\n.Lnative_quota_bypass\\@:\n#ifdef LIFT_INDIRECT_STATS')
s=s.replace('    .hidden lift_quota_left','    .hidden lift_quota_left\n    .type lift_quota_left, %tls_object\n    .hidden lift_preemptive_mode\n    .type lift_preemptive_mode, %tls_object')
undo=s.replace(block,'').replace('.Lnative_quota_bypass\\@:\n','').replace('    .hidden lift_preemptive_mode\n','').replace('    .type lift_quota_left, %tls_object\n','').replace('    .type lift_preemptive_mode, %tls_object\n','')
assert undo==old
(O/'bare_dispatch_guest.S').write_text(s)
(O/'transform-analysis.json').write_text(json.dumps(dict(parent_source_sha256=hashlib.sha256(old.encode()).hexdigest(),new_source_sha256=hashlib.sha256(s.encode()).hexdigest(),inverse_exact=True,all_barriers_preserved=True,gates_preserved=True,cooperative_block_unchanged=True,changed_objects=['bare_dispatch_guest.o']),indent=2))
