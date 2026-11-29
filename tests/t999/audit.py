import hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t999';W=Path('/mnt/v/masseffect/me1-sw2/out/t999')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'build.json').read_text())
assert all(sha(x)==h for x,h in m['unchanged_input_objects'].items())
assert all(sha(R/'tests/t999'/x)==h for x,h in m['source_sha256'].items())
for v,r in m['variants'].items():
 assert sha(O/('lift-host-t999'+v))==r['binary_sha256'];assert sha(r['parent_manifest'])==r['parent_manifest_sha256']
a,b=[m['variants'][v]['link'] for v in ['A','B']]
diff=[(x,y) for x,y in zip(a,b) if x!=y]
assert len(diff)==3 and sum(x.endswith('/sw_libc_shims.o') and y.endswith('/sw_libc_shims.o') for x,y in diff)==1
# Exactly the existing T84 observer, renamed only to permit chaining.
subprocess.run(['aarch64-linux-gnu-objcopy','--redefine-sym','t999_parent_hle=__wrap_hle_dispatch_frame',str(O/'perturb.o'),str(O/'roundtrip-perturb.o')],check=True)
assert sha(O/'roundtrip-perturb.o')==sha(next(x for x in m['unchanged_input_objects'] if x.endswith('/perturb.o')))
s=(R/'tests/t999/capture.c').read_text();fast=s[s.index('uint64_t __wrap_me1_diag_block'):s.index(' long tid=syscall(SYS_gettid);\n lock();')]
assert 'lock();' not in fast and 'observed<boundary)return result;' in fast
an=json.loads((W/'analysis.json').read_text());assert all(x['gate'] and not x['lost'] for x in an['profiles']);assert not an['selection']
print('PASS: input hashes, A/B single runtime-object difference, observer roundtrip, no global lock in ordinary block path, native acquisition')
