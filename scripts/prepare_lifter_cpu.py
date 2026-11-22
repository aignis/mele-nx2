"""Stage the installed PS4Recomp sources and apply the reviewed unsigned-high fix.

The installed checkout is read-only: its existing local fixes are preserved and
fingerprinted. No downloads or generated guest corpus replacement are performed.
"""
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

pfof = "--pfof" in sys.argv[1:]
args = [s for s in sys.argv[1:] if s != "--pfof"]
source, stage = map(lambda s: Path(s).resolve(), args)
if source == stage or source in stage.parents:
    raise SystemExit('stage must be outside the installed checkout')
stage.mkdir(parents=True, exist_ok=True)
manifest = {}
for name in ('pkg', 'cmd', 'vendor'):
    for p in (source / name).rglob('*'):
        if not p.is_file():
            continue
        rel = p.relative_to(source)
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
        manifest[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
for name in ('go.mod', 'go.sum', 'LICENSE', 'AGENTS.md', 'hello_world.elf'):
    shutil.copyfile(source / name, stage / name)
    manifest[name] = hashlib.sha256((source / name).read_bytes()).hexdigest()

originals = {}
def edit(rel, replacements):
    p = stage / rel
    before = p.read_text(encoding="utf8")
    originals[rel] = before
    after = before
    for old, new in replacements:
        if after.count(old) != 1:
            raise SystemExit(f'{rel}: expected exactly one match for {old!r}')
        after = after.replace(old, new, 1)
    p.write_bytes(after.encode())

edit('pkg/lifter/arm64_lifter.go', [
    ('case x86asm.PMULHW, x86asm.VPMULHW:',
     'case x86asm.PMULHW, x86asm.VPMULHW, x86asm.PMULHUW, x86asm.VPMULHUW:')])
edit('pkg/lifter/arm64_lifter_ext.go', [
    ('// liftPmulhw handles PMULHW and VPMULHW.',
     '// liftPmulhw handles signed and unsigned packed high-word multiplication.'),
    ('isAvx := (op == x86asm.VPMULHW)',
     'isAvx := op == x86asm.VPMULHW || op == x86asm.VPMULHUW\n'
     '\tmulLow := "    smull  v20.4s, %s.4h, %s.4h"\n'
     '\tmulHigh := "    smull2 v21.4s, %s.8h, %s.8h"\n'
     '\tif op == x86asm.PMULHUW || op == x86asm.VPMULHUW {\n'
     '\t\tmulLow = "    umull  v20.4s, %s.4h, %s.4h"\n'
     '\t\tmulHigh = "    umull2 v21.4s, %s.8h, %s.8h"\n\t}'),
    ('fmt.Sprintf("    smull  v20.4s, %s.4h, %s.4h", s1Lane, s2Lane),\n'
     '\t\t\tfmt.Sprintf("    smull2 v21.4s, %s.8h, %s.8h", s1Lane, s2Lane),',
     'fmt.Sprintf(mulLow, s1Lane, s2Lane),\n'
     '\t\t\tfmt.Sprintf(mulHigh, s1Lane, s2Lane),')])
# Decision 279: the MMX multiply produces four 32-bit words. Extract the
# high half of each word across all eight halfwords, not just the low four.
edit('pkg/lifter/arm64_lifter_mmx.go', [
    ('"    smull v18.4s, v16.4h, v17.4h",\n\t\t\t"    uzp2 v16.4h, v18.4h, v18.4h",',
     '"    smull v18.4s, v16.4h, v17.4h",\n\t\t\t"    uzp2 v16.8h, v18.8h, v18.8h",'),
    ('"    umull v18.4s, v16.4h, v17.4h",\n\t\t\t"    uzp2 v16.4h, v18.4h, v18.4h",',
     '"    umull v18.4s, v16.4h, v17.4h",\n\t\t\t"    uzp2 v16.8h, v18.8h, v18.8h",')])
edit('pkg/lifter/opcodes.go', [
    ('x86asm.PMULLW, x86asm.PMULHW, x86asm.PMADDWD,',
     'x86asm.PMULLW, x86asm.PMULHW, x86asm.PMULHUW, x86asm.VPMULHUW, x86asm.PMADDWD,')])

# Reuse the existing differential generator, retaining every directed encoding
# (including high register numbers otherwise merged by the signature sampler).
edit('cmd/lifter-difftest-me1/main.go', [
    ('flag.Parse()', 'packedHigh := flag.Bool("packed-high-only", false, "retain every packed high-word encoding only")\n\tflag.Parse()'),
    ('process := func(inst x86asm.Inst, code []byte, addr uint64, force bool) {',
     'process := func(inst x86asm.Inst, code []byte, addr uint64, force bool) {\n'
     '\t\tif *packedHigh && inst.Op != x86asm.PMULHW && inst.Op != x86asm.PMULHUW && inst.Op != x86asm.VPMULHW && inst.Op != x86asm.VPMULHUW { return }'),
    ('key := inst.Op.String() + " " + strings.Join(sig, ",") + alias',
     'key := inst.Op.String() + " " + strings.Join(sig, ",") + alias\n'
     '\t\tif *packedHigh { key += fmt.Sprintf(" {encoding=%x}", code) }')])

root = Path(__file__).resolve().parents[1]
shutil.copytree(root / 'tools/lifter-cpu', stage / 'cmd/me1-cpu-check', dirs_exist_ok=True)
for test in (root/'tools/lifter-cpu-tests').glob('*.go'):
    shutil.copyfile(test,stage/'pkg/lifter'/test.name)
if pfof:
    from apply_pfof_lifter import apply
    apply(stage, originals)
    subprocess.run(['gofmt','-w','pkg/lifter'],cwd=stage,check=True)
subprocess.run(['gofmt', '-w', 'pkg/lifter/arm64_lifter.go', 'pkg/lifter/arm64_lifter_ext.go',
                'pkg/lifter/opcodes.go', 'pkg/lifter/arm64_lifter_mmx.go', 'pkg/lifter/probe_mmx_test.go', 'cmd/lifter-difftest-me1', 'cmd/me1-cpu-check'], cwd=stage, check=True)
patch = []
for rel, before in originals.items():
    patch.extend(difflib.unified_diff(before.splitlines(True), (stage/rel).read_text(encoding='utf8').splitlines(True),
                                      fromfile='a/'+rel, tofile='b/'+rel))
(stage.parent / 'pmulhuw.patch').write_bytes(''.join(patch).encode())
(stage.parent / 'lifter-source-manifest.json').write_text(json.dumps({
    'pfof_host_context_v2':pfof, 'source': str(source), 'commit': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip(),
    'files_before': manifest,
    'files_after': {rel: hashlib.sha256((stage / rel).read_bytes()).hexdigest()
                    for rel in manifest if rel.startswith(('pkg/lifter/', 'cmd/'))},
    'added_files': {p.relative_to(stage).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in [*(stage/'cmd/me1-cpu-check').glob('*.go'),stage/'pkg/lifter/probe_mmx_test.go',*([stage/'pkg/lifter/arm64_flags_host.go',stage/'pkg/lifter/host_context_v2_test.go',stage/'pkg/disasm/me1_host_liveness.go'] if pfof else [])]},
}, indent=2))
print(f'LIFTER_STAGE_READY {stage} files={len(manifest)}')
