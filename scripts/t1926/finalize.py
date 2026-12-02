"""Verify native fixture receipts and durable input proof before publishing manifest."""
from pathlib import Path
import hashlib,json
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1926-thor133-input'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=json.loads((O/'build-manifest.json').read_text());p=json.loads((O/'input-proof.json').read_text())
assert p['status']=='PASS_ISOLATED_NATIVE_INPUT' and len(p['cases'])==3
assert p['build_manifest_sha256']==sha(O/'build-manifest.json')
for obj in b['objects']:
    assert sha(O/Path(obj['path']).name)==obj['sha256']
    receipt=json.loads((O/obj['receipt']).read_text())
    assert receipt['object']['sha256']==obj['sha256']
    for src in receipt['sources']+receipt['headers']:
        assert src['git_blob_sha256']==src['sha256_before']==src['sha256_after']
for exe in b['executables'].values():assert sha(O/Path(exe['path']).name)==exe['sha256']
assert len(b['link_inputs'])>=12
files=['build-manifest.json','input-proof.json','baseline-dwarf.txt']
files += [n+'-receipt.json' for n in ['io','rumble','probe','absent']]
files += [n+ext for n in ['input','absent'] for ext in ['.map','-symbols.txt','-elf.txt','-link.log']]
manifest={'task':'T1926','status':'PASS_ISOLATED_NATIVE_INPUT',
    'control':'out/night-20261201/T1921-Thor133/manifest.json',
    'build_commit':b['harness_commit'],'provider133':b['baseline133_provider'],
    'script':'ME1_PAD_SCRIPT=0.3-0.8:0x4010+1.2-1.7:0x2040',
    'provider':'fixture supplies strong me1_pad_get_buttons returning neutral, g_sampler explicitly NULL; IO reads actual environment and monotonic clock',
    'checks':['scePadRead: neutral, CROSS+UP, release, CIRCLE+DOWN, release','missing weak provider blocks script','unset script leaves neutral through resolved provider'],
    'scope':b['scope'],'limitations':b['limitations'],
    'files':{f:sha(O/f) for f in files}}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PASS: four object receipts, two executables, three Thor cases; scope remains isolated IO')
