from pathlib import Path
import argparse,re,json,hashlib
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();d=a.out
r=json.loads((d/'receipt.json').read_text());root=Path('/mnt/v/masseffect/me1-sw2/out/t2981-v7')
for m,h in r['original_hashes'].items():assert hashlib.sha256((root/(m+'.elf')).read_bytes()).hexdigest()==h
for m,h in r['binaries'].items():assert hashlib.sha256((d/(m+'.elf')).read_bytes()).hexdigest()==h
orig=(root/'source/native.S').read_text();new=(d/'source/native.S').read_text();marker='.global _recomp_guest_context_v2';assert orig.split(marker,1)[1]==new.split(marker,1)[1]
for f in ['tree.cpp','candidate.cpp','machine.h','diagnostics_off.h']:assert (root/'source'/f).read_bytes()==(d/'source'/f).read_bytes()
f=(d/'f4.dis').read_text();b=(d/'block.dis').read_text()
begin=f.index('<t2987_f4_begin>:');end=f.index('<t2987_f4_end>:');after=f.index('<_recomp_guest_context_v2>:');entry=f.index('<native_tree>:')
assert f[entry:begin].count('ldr')==18
assert 'cntvct_el0' in f[begin:end] and '<_fn_0x1753e10>' in f[begin:end]
assert 'nzcv' not in f[begin:end]
assert f[end:after].index('cntvct_el0')<f[end:after].index('nzcv')<f[end:after].index('str\tx19')
assert '<_recomp_indirect_call>:' in f and 'cntvct_el0' in b
assert '408cb0:' in b and '408d48:' in b and '408d14:' in b
assert b.index('408cb0:') < b.index('408d14:') < b.index('408d48:')
for result in r['results']:assert 'PASS cases=1152 callbacks=576' in result and 'traversals":1152' in result
proof=dict(status='PASS',cases_per_backend=1152,callbacks_per_backend=576,unchanged='real function bodies, callback stubs, candidate, reference and memory wrappers',f4_begin=f[begin:begin+200],f4_end=f[end:end+230],block_boundaries='CNTVCT 0x408cb0 -> 0x408d48 (normal completion); candidate BL 0x408d14; callback 0x408ce0-0x408d00; empty fast path 0x408cd0; failure path 0x408eac',limits=['CNTVCT ticks, QEMU functional only','F4 start timestamp store and BL/return plus final ISB remain timed; no overhead calibration','T2915 retains PC/quota/CheckedMemory and synthetic callback costs; no isolated emitter attribution'])
(d/'boundary-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
