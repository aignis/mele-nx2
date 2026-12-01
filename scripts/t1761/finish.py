"""Seal incremental package; no link, NRO or deployment."""
import hashlib,json,shutil,struct,subprocess
from pathlib import Path
out=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/indirect-counter')
root=out.parents[2];tmp=Path('/tmp/me1-build/t1761')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sections(p):
 b=p.read_bytes(); off=struct.unpack_from('<Q',b,40)[0]; size,num,si=struct.unpack_from('<HHH',b,58)
 rows=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(num)]
 st=rows[si]; names=b[st[4]:st[4]+st[5]]
 return {names[r[0]:].split(b'\0')[0].decode():b[r[4]:r[4]+r[5]] for r in rows if r[1]!=8}
r=json.loads((out/'results.json').read_text());assert r['status']=='BANKS_PASS'
a,b=sections(tmp/'baseline.o'),sections(out/'dispatch_gen.o')
checks={k:a[k]==b[k] for k in ('.rodata','.data.rel.ro','.rela.data.rel.ro')}
assert all(checks.values()),checks
for f in ('baseline.o','stubs.S','cache-fixture.S','routes-fixture.S','counter-qemu','cache','routes'):
 shutil.copy2(tmp/f,out/f)
checks['bare_dispatch_guest.S']=sha(out/'bare_dispatch_guest.S')=='e9d11ce2e4e5afea0ff4834f959768d849be1acc4ffcf75fac51c82d4555ad99'
assert checks['bare_dispatch_guest.S']
packet={'task':'T1761','interface':'indirect-counter-v1','status':'OBJECT_AND_BANKS_READY_REVIEW_PENDING','objects_ready':True,
 'repository_commit':r['commit'],'diagnostic_contract':'OFF freezes counter. Stable ON uses relaxed atomic increment and callback at multiples of 65536. Enable loaded once; in-flight transition may finish one sampled lookup. No reset. Cadence after OFF differs intentionally from baseline.',
 'composition':{'parent':'N01 = 139','parent_recipe':'out/barriers133/stack/handoff-t1732.json','reference':'out/133-savedata-names-prepared/receipt.json','replace_only':'dispatch_gen.o','expected_old_sha256':'c5a5820fd488a85d2e0aaa5819c6c3d60953efc0a4de3bdd0eec2f5d0d079f91','preserve':'All N01 objects, barriers, startup/wrappers, corpus, renderer, driver, quota, cache publication, ABI unchanged. No link performed; final composition and ISA/review gates remain with integrator.'},
 'identity_checks':checks,'proof':'Baseline reproduced byte-identically including DWARF; candidate compilation recorded by compile_with_receipt.py with committed sealed patch and hash-bound historical input.',
 'tests':'results.json; actual full generated table, OFF/all rows+gaps+miss, ON/reentry/cross65536, 8 threads 800000 lookup calls; ASan and UBSan native; original-provider negative; original cache GPR/SIMD/NZCV/FP/LR/quota oracles plus nested CALL/JMP reentry; 5 OFF and 5 ON route stress runs, 160000 concurrent calls each plus invalid=8 and host=2.',
 'limits':r['limits']+['No linked N01 composition, NRO, FTP or physical test','No new HLE implementation; full HLE service effects are outside this lookup-only bank','Original generated input is hash-preserved, not fully tied to its historical generator Git blob; no global provenance PASS claimed'],
 'gain':'Unknown; QEMU timings are not physical gain. Removes shared RMW only for OFF lookup entries; fast hits unaffected.',
 'artifacts':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in out.iterdir() if p.is_file() and p.name!='compose-recipe.json'}}
(out/'compose-recipe.json').write_text(json.dumps(packet,indent=2)+'\n')
print('OBJECT_AND_BANKS_READY_REVIEW_PENDING',sha(out/'dispatch_gen.o'))
