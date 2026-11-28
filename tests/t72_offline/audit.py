#!/usr/bin/env python3
"""Read-only audit of preserved T583/T235 inputs against sealed NRO72 and run70.
Run: python3 tests/t72_offline/audit.py --output out/t72-offline/evidence.json
No replay, package conversion, installation or target write is performed.
"""
import argparse
import collections
import ctypes
import hashlib
import json
from pathlib import Path
import re
import struct

HOME = Path('/home/icasula')
RUN = HOME / 'e4-ftp-nro70-build-1d6c50a5733495e010bc8a70cc2ed32b/1cbbe5433ba85d5fd475e1fba011d5e2'
BASE = HOME / 'e2-t72-all-in-one'
TREE = BASE / 'out/t72/library/tree'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

class Hash(ctypes.Structure):
    _fields_ = [('low64', ctypes.c_uint64), ('high64', ctypes.c_uint64)]

lib = ctypes.CDLL('libxxhash.so.0')
lib.XXH3_128bits.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
lib.XXH3_128bits.restype = Hash

def package(root, target_identity):
    index = (root / 'native.tsv').read_text().splitlines()
    assert index[0] == 'ME1_F952_NATIVE_V1'
    rows = []
    for row in index[2:]:
        name, size, checksum = row.split()
        assert Path(name).name == name and name != 'vkpc.bin'
        path = root / name
        data = path.read_bytes()
        h = lib.XXH3_128bits(data, len(data))
        assert len(data) == int(size)
        assert f'{h.high64:016x}{h.low64:016x}' == checksum
        assert data[:65].rstrip(b'\0').decode() == index[1]
        # All preserved inspected exports use the legacy 80-byte header.
        payload_bytes = struct.unpack_from('<Q', data, 72)[0]
        assert len(data) == 80 + payload_bytes
        rows.append({'file': name, 'sha256': sha(path)})
    names = [row['file'] for row in rows]
    versions = {struct.unpack_from('<II', (root / name).read_bytes(), 80)
                for name in names if name.endswith('.meta')}
    provenance = json.loads((root / 'provenance.json').read_text())
    return {'root': str(root), 'index_sha256': sha(root / 'native.tsv'),
            'identity': index[1], 'identity_matches72': index[1] == target_identity,
            'format': index[0], 'header_bytes': 80, 'meta_versions': sorted(versions),
            'counts': dict(collections.Counter(Path(n).suffix for n in names)),
            'source_generation': provenance['source'], 'files': rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    delivery = json.loads((BASE / 'out/t72/delivery.json').read_text())
    elf = Path(delivery['symbols']) / '72-all-in-one-ME1-nx2.elf'
    assert sha(elf) == delivery['elf_sha256']
    archive = BASE / 'out/t72/library/libshadps4_videocore_sw2.a'
    assert sha(archive) == delivery['library_sha256']
    identity = re.search(r'#define T8_CACHE_ID "([a-f0-9]+)"',
                         (TREE / 't8_cache_identity.h').read_text())[1]
    sources = [TREE / ('src/video_core/' + f) for f in
               ['cache_storage.cpp', 'renderer_vulkan/vk_pipeline_cache.cpp',
                'renderer_vulkan/vk_pipeline_serialization.cpp']]
    for path in sources:
        dependency = str(path.relative_to(TREE / 'src'))
        assert sha(path) == delivery['checks']['inputs']['repository_dependency_hashes'][dependency]
        assert 'T235::' not in path.read_text() and 't235_shader_package.h' not in path.read_text()
    blob = elf.read_bytes()
    absent = ['T235_PACKAGE', 'ME1_T8_SHADER_PACKAGE', 'ME1_F952_NATIVE_V1', 'native.tsv']
    assert all(s.encode() not in blob for s in absent)
    assert b'Skipping disk WarmUp: missing build_id' in blob
    serialization = sources[2].read_text()
    assert re.search(r'ShaderMetaVersion = 478u', serialization)
    assert 'uint64_t build_hash' in (TREE / 't8_cache_io.h').read_text()
    packages = [package(HOME / root / 'package-valid', identity) for root in
                ['e3-t235-evidence', 'e3-t235-current-bank/cases',
                 'e3-t235-resume-cases2', 'e3-t593-trace-cases']]
    assert all(not p['identity_matches72'] for p in packages)
    assert all(p['meta_versions'] == [(3, 3)] for p in packages)
    importer = HOME / 'e2-t583-prepare-gui/tools/prepare_sd.py'
    assert 'Sin precarga offline ni copia de caches.' in importer.read_text()
    raw = json.loads((HOME / 'e1-t70-audio-analysis/out/run70-audio/evidence.json').read_text())
    for name, digest in raw['verified_raw'].items():
        assert sha(RUN / name) == digest
    assert sha(RUN / 'audio-timing-intervals.csv') == raw['summary']['csv_sha256']
    lines = (RUN / 't8-upstream.log').read_text().splitlines()
    patterns = {'guest_shader_translation_and_emit': 'CompileModule: Compiling',
                'compute_pipeline_creation': 'GetComputePipeline: Compiling',
                'graphics_pipeline_creation': 'GetGraphicsPipeline: Compiling',
                'internal_tiler_detiler_shader': 'GetTilingPipeline: Compiling'}
    compilation = {}
    for category, pattern in patterns.items():
        selected = [{'line': i + 1, 'text': line} for i, line in enumerate(lines) if pattern in line]
        compilation[category] = {'count': len(selected), 'events': selected}
    assert [compilation[k]['count'] for k in patterns] == [134, 17, 72, 15]
    assert any('Preloaded 0 pipelines' in l for l in lines)
    assert any('Ignoring cache identity/size/read: vkpc.bin' in l for l in lines)
    assert not any('T235_PACKAGE' in l for l in lines)
    cases = []
    for name in ['hit-1', 'hit-2', 'reject-1', 'reject-2']:
        log = HOME / 'e3-t603-packages' / name / 'run.log'
        text = log.read_text()
        cases.append({'case': name, 'log': str(log), 'sha256': sha(log),
                      'translations': text.count('T235_TRANSLATE'),
                      'exact_specialization_hits': text.count('T235_SPECIALIZATION exact_hit'),
                      'package_status': [l for l in text.splitlines() if
                       'T235_PACKAGE accepted' in l or 'T235_PACKAGE rejected' in l]})
    assert [c['translations'] for c in cases] == [0, 0, 71, 71]
    result = {
        'status': 'PASS audit; existing packages incompatible with sealed NRO72',
        'nro72': {'build_id': delivery['build_id'], 'source_commit': delivery['source_commit'],
                  'elf_sha256': sha(elf), 'archive_sha256': sha(archive),
                  'identity': identity, 'blob_header_bytes': 88, 'serialization_version': 478,
                  'absent_ELF_markers': absent, 'source_sha256': {str(p): sha(p) for p in sources}},
        'T583': {'source': str(importer), 'sha256': sha(importer),
                 'scope': 'Guest/SD preparer tied to NRO54 receipt; does not export or install offline shaders. Do not rebuild it to test T235.'},
        'packages': packages, 'preserved_PC_logs': cases,
        'coverage_limits': ['71 native variants and45 pipeline keys of generic-flip1686 replay, not whole-game coverage.',
                            'A variant requires exact stage/runtime/resources/initial bindings and serializer/Profile ABI; matching program hash alone is insufficient.',
                            'T593 ordinary controls are not byte-repeatable; T603 matching RGBA uses blocking diagnostic GPU readbacks. Neither proves current physical acceptance.'],
        'activation_and_fallback': {
            'T235_PC': 'ME1_T8_SHADER_PACKAGE=<existing package directory>; isolated fresh ME1_T8_CACHE_DIR and XDG_DATA_HOME per case.',
            'T235_Switch_when_linked': 'Fixed sdmc:/switch/me1-shader-package/native.tsv; no environment toggle.',
            'gates': 'Manifest magic/identity, indexed size/XXH3, blob identity/build where present, exact Profile bytes, metadata/SPIR-V checks; native reader checks versions; GetProgram checks specialization.',
            'logs': 'T235_PACKAGE accepted/hit proves file selection, not exact specialization. Require T235_SPECIALIZATION exact_hit and translation counters. rejected=<reason> fallback=translate means ordinary translation.',
            'NRO72': 'No T235 reader linked, so no activation or meaningful package trial exists with this binary. Ordinary build/profile-scoped native cache WarmUp remains active; no manual injection or identity relabeling.'},
        'exact_incompatibility': ['T235 Open/Select loader absent from compiled source and exact sealed ELF.',
                                'Inspected PC compiler identities differ from Switch72 identity.',
                                'Preserved native packages have80-byte headers and metadata version3;72 requires88-byte header including build_hash and serializer478. Changing TSV identity cannot convert layout or specialization.'],
        'run70': {'compilation': compilation, 'preloaded_pipelines': 0,
                  'vkpc': 'identity/size/read rejected at startup; portable-package hit absent',
                  'audio': raw['summary'],
                  'clock_join': 'Unavailable: upstream uses civil timestamps, retained audio uses monotonic ms/ns. No paired-clock anchor in supplied raw files; no exact compile/empty overlap or causal attribution can be established.',
                  'durations': 'CompileModule log precedes TranslateProgram/EmitSPIRV and module creation; pipeline log precedes Vulkan pipeline construction. These start messages do not measure driver compile duration or completion.',
                  'assets': 'No timestamped asset-read/decompression spans in supplied raw set. img_upload_bytes/rt_reuploads measure GPU image transfers, not disk asset load or UE3 decompression. Offline shaders cannot be claimed to remove asset stalls.'},
        'next_test': 'Current72: stop at incompatibility; installing package would be inert. A future loader-enabled binary needs a target-compatible export and isolated baseline/hit/reject runs with exact-hit/translation counters, full RGBA repeatability, underrun deltas and clock alignment. No NRO or package is produced by this audit.',
        'vkpc_limit': 'Device/driver/build-specific Vulkan pipeline cache; never a portable shader package.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print('PASS: sealed72 identity and no loader; four packages checked; run70 raw hashes and compilation counts; PC hit/reject logs. Evidence:', args.output)

if __name__ == '__main__':
    main()
