#!/usr/bin/env python3
"""Locate and hash-check the effective assembler inputs, without claiming a Go generator identity."""
import datetime
import hashlib
import json
import re
from pathlib import Path

ROOT = Path('/mnt/v/masseffect/me1-sw2')
PRODUCER = Path('/home/icasula/e2-t1214-profiler/out/t1214')


def sha(b):
    return hashlib.sha256(b).hexdigest()


manifest_path = ROOT / 'out/profiler84-inputs/compilation-manifest.json'
manifest = json.loads(manifest_path.read_text())
proof_path = PRODUCER / 'corpus-source-proof.json'
proof = json.loads(proof_path.read_text())
proof_rows = {r['name']: r for r in proof['rows']}
reference = json.loads((ROOT / 'out/133-savedata-names-prepared/receipt.json').read_text())
objects = {Path(p).name: h for p, h in reference['corpus'].items()}
rows = []
overrides = {
    'code_008.o': ('out/127-cpu-jumptables/objects/code_008.o', 'out/127-cpu-jumptables/t1511/code_008.s', 'out/127-cpu-jumptables/receipt.json'),
    'code_111.o': ('out/126-cpu-jumptable/objects/code_111.o', 'out/126-cpu-jumptable/code_111.s', 'out/126-cpu-jumptable/receipt.json'),
}
for row in manifest['objects']:
    source = ROOT / 'out/profiler84-inputs' / row['source']['relative_path']
    raw = source.read_bytes()
    expected = row['source']['sha256']
    assert sha(raw) == expected
    name = row['name']
    actual_source = PRODUCER / 'corpus' / Path(name).with_suffix('.s')
    actual = actual_source.read_bytes()
    p = proof_rows[name]
    assert sha(actual) == p['instrumented_source_sha256']
    stripped = re.sub(rb'    // PF BEGIN\n.*?    // PF END\n', b'', actual, flags=re.S)
    assert stripped == raw and expected == p['original_source_sha256']
    actual_object = PRODUCER / 'corpus' / name
    assert sha(actual_object.read_bytes()) == p['object_sha256']
    override_receipt = None
    if name in overrides:
        obj, src, receipt = overrides[name]
        actual_object, actual_source = ROOT / obj, ROOT / src
        actual = actual_source.read_bytes()
        rd = json.loads((ROOT / receipt).read_text())
        replacement = next(x for x in rd['replacements'] if Path(x['path']).name == name)
        assert replacement['sha256'] == objects[name]
        override_receipt = dict(path=receipt, sha256=sha((ROOT / receipt).read_bytes()),
                                recompiler_commit=rd['recompiler_commit'], recompiler_worktree=rd['recompiler_worktree'])
    assert sha(actual_object.read_bytes()) == objects[name]
    rows.append(dict(object=name, original_source=str(source.relative_to(ROOT)),
                     original_source_sha256=expected, effective_133_source=str(actual_source),
                     effective_133_source_sha256=sha(actual), effective_133_object=str(actual_object),
                     effective_133_object_sha256=objects[name], override_receipt=override_receipt))
assert len(rows) == 466
data = dict(
    task='T1732 (Entradas efectivas para lifter)', utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    status='PASS_INPUT_IDENTITY_ONLY', objects=466, t1214_objects_unchanged=464, later_overrides=2,
    source_manifest=str(manifest_path.relative_to(ROOT)), source_manifest_sha256=sha(manifest_path.read_bytes()),
    instrumented_source_proof=str(proof_path), instrumented_source_proof_sha256=sha(proof_path.read_bytes()),
    producer='scripts/t1214_prepare.py extracts the corrected T1205 corpus; scripts/t1214_corpus.py verifies hook removal',
    archived_producer='out/t1205/utility/source/corpus.py',
    archived_package_commit='5b425c456a844696f2b276ebb9d26a7dd95d5579',
    corrected_manifest='out/t1205/utility/corrected-manifest.json',
    corrected_archive='out/t1205/utility/corrected-corpus.tar.gz',
    continue_from='464 T1214 assembler sources plus code_008.s from 127/t1511 and code_111.s from 126, unchanged 133 runtime; preserve corrected profiler hook classification and both jumptable deltas.',
    lifter_candidate='C:/src/PS4Recomp-t1511/pkg/lifter/arm64_lifter.go readMemTo/writeMemFrom',
    lifter_candidate_commit='ff6cb04e9a7d8c4dd2913bbac408cee7166d922d',
    lifter_candidate_limit='This is the clean producer pinned by the last CPU override 127, not a proven whole-133 corpus generator. C:/src/PS4Recomp is dirty and must not be used. Do not edit the historical t1511 worktree.',
    next_required='Continue ff6cb04e in the fixed compiler worktree on a numbered task branch; prove non-escape/exclusivity before removing private-memory barriers, retain conservative fallback; fresh 113 QEMU and 22 litmus gates.',
    no_generator_to_object_provenance_claim=True, rows=rows,
)
dest = ROOT / 'out/barriers133/inputs142-t1732.json'
if dest.exists():
    previous = json.loads(dest.read_text())
    previous.pop('utc')
    current = dict(data)
    current.pop('utc')
    assert previous == current, 'Existing evidence differs; preserve it and use a new task output'
else:
    dest.write_text(json.dumps(data, indent=2) + '\n')
print('142 inputs: 466 assembler sources and effective 133 objects verified', sha(dest.read_bytes()))
