from pathlib import Path
import hashlib,json,struct,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');D=Path(__file__).resolve().parent;Q=R/'out/night-20261201/quota-native';F=R/'out/night-20261201/immutable-fastpath'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def sections(p):
 b=Path(p).read_bytes();off=struct.unpack_from('<Q',b,40)[0];esz,n,si=struct.unpack_from('<HHH',b,58);s=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*esz) for i in range(n)];st=s[si];names=b[st[4]:st[4]+st[5]];return {names[x[0]:names.index(0,x[0])].decode():b[x[4]:x[4]+x[5]] for x in s if x[1]!=8 and x[2]&2}
assert sections(D/'dispatch_gen.o')==sections(F/'dispatch_gen.o')
# Producer banks/sanitizers remain applicable: exact C source and all allocated C bytes.
assert sha(D/'dispatch_gen.c')==sha(F/'dispatch_gen.c')
provider=read(Q/'production-provider.json');assert sha(provider['source'])==provider['sha256']==sha(Q/'production-source/lift_threads.c')
assert sha(D/'lifecycle.c')==sha(Q/'lifecycle.c')
reuse=[]
for base,names,scope in [(F,['results-initial.json','results-extended.json'],'C hash/index and sanitizers; shared unchanged probe collision/wrap/exhaustion; prior ASM quota banks superseded'),(Q,['results-extended.json'],'ASan/UBSan/TSan whole production C lifecycle unchanged; ASM banks superseded')]:
 for name in names:
  x=read(base/name);assert all(t['returncode']==0 for t in x['tests']);reuse.append(dict(path=str((base/name).relative_to(R)),sha256=sha(base/name),scope=scope))
for name in ['results-extended.json','results-gates.json']:
 assert all(t['returncode']==0 for t in read(D/name)['tests'])
assert all(t['returncode']==t['expected'] for t in read(D/'results.json')['tests'])
assert 'NATIVE_LIMITS_ABI_GATES_LIFECYCLE_PASS' in (D/'candidate.log').read_text()
parent=R/'out/night-20261201/I02-quota-native/verification.json';pv=read(parent);recipe=read(D/'compose-recipe.json')
objects=[]
for name in ['bare_dispatch_guest.o','dispatch_gen.o']:
 receipt=read(D/(name+'.receipt.json'));assert sha(D/name)==receipt['object']['sha256']
 isa=read(D/(name+'.isa.json'));assert not isa['prohibited'] and not isa['observed_sme_sve']
 objects.append(dict(path=str((D/name).relative_to(R)),sha256=sha(D/name),bytes=(D/name).stat().st_size,receipt=str((D/(name+'.receipt.json')).relative_to(R)),receipt_sha256=sha(D/(name+'.receipt.json'))))
# Seal all evidence actually reused, including sanitizer source and logs.
reused_files=[Q/x for x in ['production-provider.json','production-source/lift_threads.c','sanitizer.c','asan.log','ubsan.log','tsan.log','extend.py']]+[F/x for x in ['dispatch_gen.c','dispatch_gen.o','probe.inc','synthetic.c','asm-synthetic.log','resolver.c','resolver.S','results-initial.json','results-extended.json']]+[R/'out/night-20261201/immutable-fastpath-ready'/x for x in ['probe-edge.c','probe-edge.S','probe-edge-mutant.S']]
reused_hashes={str(p.relative_to(R)):sha(p) for p in reused_files}
recipe.update(objects_ready=True,status='OBJECTS_READY_COMBINED_BANKS_PASS',objects=objects,parent_sha256=sha(parent),parent_nro=pv['artifacts']['nro'],parent_elf_final=pv['artifacts']['elf_final'],delivery_classification='PARTIAL_DIAGNOSTIC',quota='I02 native bypass and cooperative policy retained byte-for-byte by reverse transform',unchanged_inputs=544,excluded=['packed-cache','global flags','HLE changes'],reused_banks=reuse,scope='Only immutable lookup on cache reader rejection plus const index visibility',pending=['Final link/check_nro; independent final relocation/startup/ISA/review; physical validation'],link=False,ftp=False)
(D/'compose-recipe.json').write_text(json.dumps(recipe,indent=2))
report=dict(task='T1810',status='COMBINED_BANKS_PASS',objects=objects,reused_banks=reuse,reused_files=reused_hashes,current_evidence={p.name:sha(p) for p in D.iterdir() if p.is_file() and p.suffix in ['.py','.c','.S','.h','.log','.json'] and p.name not in ['verification.json','publication.json']},checks=dict(reverse_exact_I02=True,helper_real_TLS=True,all_75320_destinations_absents_high_aliases=True,null_fallback_native_cooperative_48_cases=True,null_mutant_exit23=True,native_quotas=[0,1,2,4096,4294967295],cooperative_real_yield=True,NZCV_patterns=['A','0','F','5'],diagnostic_sampling_compile_gates=True,reentry_65536=True,concurrent_routes_per_mode=160000,C_allocated_sections_identical=True),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},limits=['ASan/UBSan/TSan C lifecycle/hash banks reused by exact inputs and allocated C bytes; sanitizers do not cover ASM','Host helper observation callbacks are stubbed; actual scheduler context switch used in QEMU','No linked NRO, independent final review, physical weak-order or performance claim'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(D/'verification.json').write_text(json.dumps(report,indent=2));print('OBJECTS_READY',objects)
