"""Publish the ISA-only receipt after the read-only scan and binding checks."""
from pathlib import Path
import json, hashlib, shutil, datetime
R=Path('V:/masseffect/me1-sw2')
O=R/'out/night-20261201/C-profiler-on133'
E=O/'isa-evidence-t1929'
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
    return h.hexdigest()
v=load(O/'verification.json')
hashes={k:sha(R/x['path']) for k,x in v['artifacts'].items()}
assert all(hashes[k]==x['sha256'] for k,x in v['artifacts'].items())
assert hashes['elf_final']=='3c563805cef5dd3486b744373f67b28e771751f6b252abb0578728b8cc8e2ca0'
assert hashes['nro']=='e0526d1fb541a3c3d8ba5a3e274096586ac8e5f9b351b5f55937eef8bf69796e'
base=load(R/'out/133-savedata-names-prepared/isa-final.json')
assert sha(R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf')==base['hashes']['elf_sha256']
assert sha(R/'out/133-savedata-names-prepared/133-savedata-names-ME1.nro')==base['hashes']['nro_sha256']
a=load(E/'isa.json'); cov=load(E/'coverage.json'); guards=load(E/'guards.json')
assert not a['prohibited'] and len(a['observed_sme_sve'])==20
raw=load(E/'raw-word-scan.json')
assert {int(x['address'],16) for x in raw['hits']} == {int(x[1].split(':')[0],16) for x in a['observed_sme_sve']}
assert guards['readonly_zero'] and len(guards['proofs'])==2
inp=load(E/'input-preservation.json'); objs=load(E/'changed-object-audits.json')
assert len(inp['preserved'])==538 and len(inp['changed'])==8 and len(objs)==11
for name in ['nro-elf-binding','segment-coverage','libgcc-final','dictionary-binding']:
    assert load(E/(name+'.json'))['status']=='PASS'
for p in Path(__file__).parent.glob('*.py'): shutil.copy2(p,E/p.name)
proofs={p.name:sha(p) for p in sorted(E.iterdir()) if p.is_file() and p.suffix in ('.json','.py','.log','.dis')}
result=dict(task='T1929',status='PASS_ISA_ONLY',verdict='PASS',global_pass=False,
    utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope='538 inputs inherited by exact133 hash; all 8 changed inputs expanded to 11 executable objects/members; full final-ELF disassembly and raw executable-word sweep',
    hashes=dict(artifacts=hashes,verification=sha(O/'verification.json'),parent_isa=sha(R/'out/133-savedata-names-prepared/isa-final.json'),auditor=sha(R/'out/133-savedata-names-isa/audit.py')),
    inheritance=dict(parent='133',parent_ELF_sha256=base['hashes']['elf_sha256'],parent_NRO_sha256=base['hashes']['nro_sha256'],
        preserved_inputs=538,changed_inputs=8,corpus_preserved=466,ordered_LOAD=554,crt_hashes_verified=True),
    coverage=cov,segment_coverage=load(E/'segment-coverage.json'),
    full_elf_audit=a,changed_objects=objs,archive_deltas=load(E/'archive-deltas.json'),
    auditor_note_clarification='Legacy note describes historical unwinder findings, not this candidate: five unguarded unwinder cntd are absent; all 20 present raw hits match the guarded helper observations',
    binding=load(E/'nro-elf-binding.json'),libgcc=load(E/'libgcc-final.json'),guards=guards,
    dictionary=load(E/'dictionary-binding.json'),
    findings=['All four profiler archive members differ from exact133 OFF, although composition receipt lists two versus an intermediate ON archive; all four audited here',
        'Renderer archive: 1 changed member, 186 preserved by member hash',
        '20 remaining SME/SVE observations confined to readonly-zero guarded libgcc helpers; sole cntd is guarded, historical unwinder cntd absent',
        'Every nonempty executable section of all 11 changed objects/members is accounted as linked or explicitly discarded by final map'],
    limits=['ISA-only result, not a global provenance/functional/physical PASS; delivery remains PARTIAL_DIAGNOSTIC',
        'Inherited full source-to-object provenance not accredited; identities inherit the accepted133 manifest and ISA receipt',
        'ISA detection uses the existing accredited auditor and raw-word policy masks, not exhaustive proof of all architecture extensions or runtime control flow',
        'Changed-object link evidence is exact selected input/member hash plus map provider, section and size; no independent replay of every linker relocation',
        'ELF mapping symbols distinguish instructions and embedded data; raw sweep covers every executable word including data and reports selected policy encodings',
        'Guest imports metadata inherited; ELF dictionary addresses verified before runtime relocation; no physical activation/durable capture checked',
        'Generated NRO metadata +0x10..+0x80 skipped by verified entry branch; all mapped code/RO/data outside metadata compared byte-for-byte; no complete asset regeneration'],
    candidate_modified=False,candidate_recompiled=False,FTP=False,banks_repeated=False,
    evidence_directory='out/night-20261201/C-profiler-on133/isa-evidence-t1929',proof_sha256=proofs)
(O/'isa.json').write_text(json.dumps(result,indent=2)+'\n')
dest=Path('metadata/t1929');dest.mkdir(parents=True,exist_ok=True)
shutil.copy2(O/'isa.json',dest/'isa.json')
for p in E.iterdir():
    if p.is_file() and p.suffix in ('.json','.log','.dis'):shutil.copy2(p,dest/p.name if p.name!='isa.json' else dest/'full-elf-isa.json')
print('PASS_ISA_ONLY',len(objs),cov['raw_all_executable_words'],hashes['nro'])
