from pathlib import Path
import hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
b=read(R/'out/t2610-v1/identity.json')['selected']['switch'];i=read(R/'out/t2643/identity.json');s=i['selected']['switch']
for p,h in s.items():assert sha(p)==h,p
removed={p:h for p,h in b.items() if s.get(p)!=h};added={p:h for p,h in s.items() if b.get(p)!=h};assert len(removed)==len(added)==2
assert all(Path(p).name in ('sw_libc_shims.o','sw_libm_shims.o') for p in list(removed)+list(added))
assert s[str(R/'out/t2602/driver/lib/libouncevk.a')]=='64c0ef323fe74891ebea55cf615b26b470466bf5e2bde23a1b0bb99abbb95568'
for p in ('runtime/bare/libm_shims.c','runtime/bare/hle_call.h','runtime/switch/source/lift_hle_route.h'):assert (W/p).read_text()==(R/'out/t2643/source'/p).read_text(),p
assert (W/'runtime/switch/source/sw_libc_shims125.c').read_text()==(R/'out/t2643/sw_libc_shims.c').read_text()
r=read(R/'out/t2643/receipt.json')
for n,d in r['artifacts'].items():assert sha(R/'out/t2643'/n)==d['sha256'],n
result=dict(task='T2695',base='F4-V1+T2592 accepted decision835',selected_verified=len(s),removed=removed,added=added,source_headers='T2592 f68da6bc; exact effective Switch libc adaptation verified against T2643 compiled source; three math/header inputs identical',driver='T2602 unchanged',nro='out/t2643/F4-V1-T2592-ME1.nro',sha256='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632',gates='T2643 QEMU/check_nro/incremental ISA retained; unique review T2651 approved as recorded by T2655 authorized delivery',recipe='scripts/t2643/build.py, transform.py, compose.py, isa.py; out/t2643/compile-recipe.json and run-link.sh',delivery='Reuse exact accepted binary; no rebuild/relink or FTP performed',menu='T2674 source viewport remains integrated, not part of this previously accepted NRO; next changed binary requires its compile/link and gates',provenance='PARTIAL inherited source-object coverage, no global PASS')
for p in (W/'metadata/tasks/T2695/identity.json',R/'out/t2695/identity.json'):p.write_text(json.dumps(result,indent=2)+'\n')
print('PASS: 538 selected identities; two-object math delta; effective sources/headers; driver and accepted artifacts')
