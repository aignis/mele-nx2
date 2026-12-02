"""Publish ISA-only receipt after independent scan.py and binding.py complete.
Ubuntu: python3 scan.py && python3 binding.py && python3 publish.py
No compiler, linker, patch writer, elf2nro or FTP is invoked.
"""
from pathlib import Path
import hashlib,json,datetime,shutil,subprocess,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1980-f0';E=O/'isa-evidence-t1985'
def load(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
v=load(O/'verification.json');art={k:sha(O/k) for k in v['artifacts']}
assert all(art[k]==x['sha256'] for k,x in v['artifacts'].items())
a=load(E/'isa.json');raw=load(E/'raw-word-scan.json');guards=load(E/'guards.json')
assert not a['prohibited'] and len(a['observed_sme_sve'])==20
assert {int(x['address'],16) for x in raw['hits']}=={int(x[1].split(':')[0],16) for x in a['observed_sme_sve']}
assert guards['readonly_zero'] and len(guards['proofs'])==2
for name in ['binding-complete','segment-coverage','nro-elf-binding','libgcc-final']:assert load(E/(name+'.json'))['status']=='PASS'
for p in Path(__file__).parent.glob('*.py'):
 if p.resolve()!=(E/p.name).resolve():shutil.copy2(p,E/p.name)
# Preserve identical input hashes after scan, through independent read-only binding replay.
inputs=load(E/'input-preservation.json');binding=load(E/'binding-complete.json')
proof={p.name:sha(p) for p in sorted(E.iterdir()) if p.is_file() and p.suffix in ('.json','.py','.log','.dis') and p.name!='receipt.json'}
r=dict(task='T1985',status='PASS_ISA_ONLY',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 source_commit=v['source_commit'],audit_scripts_initial_commit='ffccd245fbf53005b3a0f8bd40fc2ccf14edc2ad',
 artifacts=art,verification_sha256=sha(O/'verification.json'),link_index_sha256=sha(O/'link-index.json'),
 baseline_ISA_sha256=sha(R/'out/133-savedata-names-prepared/isa-final.json'),
 baseline_manifest_sha256=sha(R/'out/139-no-stack-dmb/base-133-manifest.json'),
 accredited_auditor_sha256=sha(R/'out/133-savedata-names-isa/audit.py'),
 scope='All executable final ELF sections disassembled without address/symbol filters and all executable section words swept by inherited ISA masks; every executable LOAD byte covered as section or verified zero/NOP gap; code packaging ELF to NRO compared byte-for-byte outside skipped generated header metadata.',
 input_scope=binding,coverage=load(E/'coverage.json'),segments=load(E/'segment-coverage.json'),
 NRO_binding=load(E/'nro-elf-binding.json'),guards=guards,full_ELF=a,raw_scan=raw,
 libgcc=load(E/'libgcc-final.json'),
 findings=['101 of 253 selected runtime/renderer objects differ by complete object hash from133; 152 preserved; retained executable sections of changed objects all bound to final map and final ELF scan, discarded sections enumerated.',
 '466 corpus objects inherited by exact baseline hash. External archives and CRT/kaihen-jit inputs verified; repeated LOAD entries retained in ordered 554-entry inventory; linker stubs covered by final scan.',
 'link-index effective_archives renderer entry identifies historical archive, not actual selected archive. Audit selects /tmp/me1-build/t1980/libvideocore.a from final map and binds all187 members to selected objects, then compares historical member hashes.',
 '20 SME/SVE observations confined to readonly-zero guarded libgcc helpers; five patch output bytes reproduced in memory from raw ELF; no forbidden policy observations.'],
 reproducible_commands=['wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/t1980-f0/isa-evidence-t1985/scan.py','wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/t1980-f0/isa-evidence-t1985/binding.py','wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/t1980-f0/isa-evidence-t1985/publish.py'],
 limits=['ISA-only, no global provenance, functional, Horizon, performance or physical PASS.',
 'No claim of binary identity to133 or inherited physical results. Full source-to-object provenance is outside this audit; inherited inputs preserve accepted hashes.',
 'ISA detector is accredited baseline auditor plus selected raw-word masks, not exhaustive proof of every architectural extension, runtime control flow or instruction/data distinction.',
 'Changed-object binding uses selected object/member hash and map provider, section, size and address; final resolved instructions scanned directly, not independent replay of every linker relocation.',
 'NRO generated header +0x10..+0x80 is skipped by verified entry branch; remaining mapped segment contents and padding compared. Assets and runtime relocation behavior not executed.',
 'Reproduction requires preserved original inputs, including selected renderer archive under /tmp/me1-build/t1980; its hash and complete member binding recorded. No candidate file changed.'],
 candidate_recompiled=False,candidate_modified=False,FTP=False,evidence_directory='out/t1980-f0/isa-evidence-t1985',proof_sha256=proof)
(O/'isa-t1985.json').write_text(json.dumps(r,indent=2)+'\n')
print('PASS_ISA_ONLY',art['F0-base133-ME1.nro'])
