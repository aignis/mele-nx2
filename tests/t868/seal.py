from pathlib import Path
import hashlib,json,subprocess,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t868'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(r/'scripts'));from cpu_abi import require
runtime=json.loads((out/'runtime.json').read_text());objects=runtime['objects'];assert len(objects)==10
assert len(require([o['object'] for o in objects]))==10
for row in objects:assert sha(Path(row['object']))==row['sha256'] and sha(Path(row['depfile']))==row['depfile_sha256']
rsp=Path('/home/icasula/e2-t823-nro77/out/77-context-ME1-objects-lift-elf.rsp');cpu=rsp.read_text().splitlines();assert len(cpu)==466 and len(require(cpu))==466
verify=json.loads((out/'verify-results.json').read_text());assert all(x['rc']==0 for x in verify['results'])
audit=json.loads((out/'elf-audit/audit.json').read_text());assert len(audit['symbols'])==10
# Last-known diagnostic semantics are explicit and survive actual session writes.
for mode in ['0','1']:
 text=(out/('sampler-mode'+mode)/'telemetry.log').read_text();assert text.count('BOUNDARY_STALL')==1 and 'liveness=unknown' in text and 'image_base=0x' in text
sources={str(p.relative_to(r)):sha(p) for p in r.glob('tests/t868/*') if p.is_file()}
for rel in subprocess.check_output(['git','-C',str(r),'diff','5ea312be0498091b808c72df43fbf9f97d9b721e','--name-only'],text=True).splitlines():
 p=r/rel
 if p.is_file():sources[rel]=sha(p)
sources['runtime/bare/boundary_diag.h']=sha(r/'runtime/bare/boundary_diag.h')
evidence={}
for p in out.rglob('*'):
 if p.is_file() and (p.suffix in ['.json','.log','.txt'] or p.name=='telemetry.log') and p.name!='delivery.json':evidence[str(p)]=sha(p)
for rel in ['context/results.json','boundaries/results.json','indirect/results.json']:
 p=r/'out/t823/final'/rel;evidence[str(p)]=sha(p)
p=out/'regression-final/hle/results.json';assert p.exists();evidence[str(p)]=sha(p)
receipt=dict(task='T868',base='5ea312be0498091b808c72df43fbf9f97d9b721e',commit=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip(),branch='e1/t868-context-stop',status='READY_FOR_E2_OBJECT_REPLACEMENT_NO_NRO',runtime_replacements=objects,cpu_corpus_rsp=str(rsp),cpu_corpus_rsp_sha256=sha(rsp),cpu_objects_unchanged=466,defines='-DLIFT_BOUNDARY_DIAG -DLIFT_CONTEXT_ASSERT -DME1_FAST_HLE=1 -DLIFT_NOLOG',audit=str(out/'elf-audit/audit.json'),sources=sources,evidence=evidence,
 integration='Start from exact77/5ea312be recipe, preserve its 466 corpus objects and all other runtime objects/libraries. Replace precisely these10 named runtime objects with the sealed uniform ABI3 set. No80/75b/PF/CFINV/DMB variants. Existing sampler invokes profile once per5s. No NRO or FTP authorized here.',
 tags={'2':'host returned before refresh; x18 may be caller-clobbered','3':'context refreshed before guest resume','10':'enter guest','11':'guest returned to C wrapper','20':'enter shim host','21':'enter external host','22':'enter fast HLE host','30':'enter Bink yield (unused in current ELF)','31':'enter Oodle (unused in current ELF)','32':'enter slow spin host','33':'enter indirect diagnostic/lookup','34':'enter host-address indirect target'},
 limitations=['No cause of physical black77 established; no omission found in audited linked boundaries. No performance or Switch physical validation claim.',
 'Captures per-OS-TLS-owner last known boundaries. Not a current PC/LR, current guest RIP or global simultaneous stop. Thread liveness unknown; context pointers are not dereferenced by sampler.',
 'x18 mismatch at tag2 may be legitimate host scratch. Match required only after refresh/in guest.',
 'Registry64 non-reused OS owners; extra owners skipped and total owner count reports overflow. In-progress records return busy after8 reads; never a mixed record.',
 'Watchdog emits once per process after20s without observed frames (5s sampling). Frame source absence does not trigger. Initial PROFILE valid=0 frames=0 remains an observation of zero frames, not proof of guest inactivity.',
 'No svcGetThreadContext3, remote thread suspension or exception interception. Last boundary can predate an uninstrumented leaf/hot guest loop.',
 'Diagnostic overhead and TLS/kernel x18 behavior require later console evidence; 80 kept untouched.'],NRO=False,FTP=False)
(out/'delivery.json').write_text(json.dumps(receipt,indent=2));print('SEALED_PASS ABI3 10 replacements,466 unchanged CPU objects; QEMU final + real sampler20s single report')
