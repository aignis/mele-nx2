"""Run in a fresh output directory: python3 tests/t1110/run.py /absolute/output."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from build import BASE, E2, TEST, build, sha

OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=False)
build(OUT)
(OUT/'userdata').mkdir()
NATIVE = Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid')
MANIFEST = json.loads((E2/'out/t1102/manifest.json').read_text())
DECODER = E2/'out/t1078/decoder-final/decode'
ENV = dict(os.environ, XDG_DATA_HOME=str(OUT/'userdata'))
SEEDS = (85, 170)
rows = []
keys = {}
negatives = []

def run(*args, env=ENV, reject=None):
    result = subprocess.run(list(map(str,args)), env=env, text=True, capture_output=True)
    if reject:
        if result.returncode != 1 or reject not in result.stderr:
            raise RuntimeError((args, result.returncode, result.stderr))
        negatives.append(reject)
    elif result.returncode:
        raise RuntimeError((args,result.stderr[-1800:]))
    return result.stdout

def raw(path, target):
    target.write_bytes(path.read_bytes()[88:])
    return target

def decode(kind, path):
    return json.loads(run(DECODER,kind,path).splitlines()[0])

def native_intact():
    assert all(sha(NATIVE/n) == h for n,h in MANIFEST['native_files'].items())

native_intact()
assert sha(DECODER) == MANIFEST['decoder_sha256']
translations = json.loads((BASE/'result.json').read_text())['translations']
assert len(translations) == len({r['capture'] for r in translations}) == 109
for row in translations:
    name = row['capture']
    folder = OUT/name
    folder.mkdir()
    prepared = E2/'out/t1078'/name/'prepared'
    captured = json.loads((prepared/'capture.json').read_text())['files']
    assert all(sha(prepared/n)==v['sha256'] for n,v in captured.items())
    original = BASE/name/'generation'
    assert row['files'] == {p.name:sha(p) for p in original.iterdir()}
    meta = next(original.glob('*.meta')).name
    spv = next(original.glob('*.spv')).name
    ref = raw(NATIVE/meta, folder/'native.raw')
    assert ref.read_bytes() == (prepared/'meta478').read_bytes()
    state = decode('meta',ref)
    assert meta == f"0x{state['permutation_hash']:016x}.meta"
    assert spv == f"0x{state['program_hash']:016x}_{state['permutation_index']}.spv"
    results = {}
    for seed in (None,*SEEDS):
        dest = original if seed is None else folder/str(seed)
        if seed is not None:
            run(OUT/'translate','--coherent',prepared,dest,env=dict(ENV,T1110_SEED=str(seed)))
        data = raw(dest/meta, folder/f'{seed}.raw')
        assert decode('meta',data) == state
        run(OUT/'compare','meta',ref,data)
        assert (dest/meta).read_bytes()[:88] == (NATIVE/meta).read_bytes()[:88]
        assert (dest/spv).read_bytes() == (NATIVE/spv).read_bytes()
        assert (dest/'profile.bin').read_bytes() == (NATIVE/'profile.bin').read_bytes()
        results[str(seed)] = sha(dest/meta)
    assert results['85'] != results['170']
    run(OUT/'compare','meta',folder/'85.raw',folder/'170.raw')
    rows.append(dict(capture=name,meta=meta,spv=spv,state=state,metadata=results))
    if len(rows)==1:
        spans = {parts[0]:int(parts[1]) for line in
                 (E2/'out/t1104'/f'{name}.map.log').read_text().splitlines()
                 if len(parts:=line.split())==3 and parts[1].isdigit()}
        for field,reason in [('info.pgm_hash','active metadata'),('spec.start','specialization'),
                             ('active.buffers','active metadata')]:
            mutated = bytearray(ref.read_bytes())
            mutated[spans[field]] ^= 1
            bad = folder/'negative.raw'
            bad.write_bytes(mutated)
            decode('meta',bad)
            run(OUT/'compare','meta',ref,bad,reject=reason)

# Exercise complete native key/support records and resolve their ordered stage
# slots against each trial. Stages not captured on PC are explicit native inputs.
by_hash = {r['state']['permutation_hash']:r for r in rows}
assert len(by_hash)==109
pc_compute = E2/'out/t1090-compute89-final/package'
for trial in SEEDS:
    gen = OUT/f'generation-{trial}'
    gen.mkdir()
    for n in MANIFEST['native_files']:
        shutil.copyfile(NATIVE/n,gen/n)
    for row in rows:
        for n in (row['meta'],row['spv']):
            shutil.copyfile(OUT/row['capture']/str(trial)/n,gen/n)
    for k in pc_compute.glob('*.key'):
        shutil.copyfile(k,gen/k.name)
    for k,expected in MANIFEST['keys'].items():
        a = raw(NATIVE/k, OUT/'key-native.raw')
        b = raw(gen/k, OUT/'key-trial.raw')
        assert decode('key',a) == decode('key',b) == expected
        run(OUT/'compare','key',a,b)
        linked = []
        pair_paths = []
        for h in expected['references']:
            if not h:
                pair_paths.extend(["-", "-"])
                linked.append(None)
                continue
            n = f'0x{h:016x}.meta'
            native_stage = raw(NATIVE/n,OUT/(n+'.native.raw'))
            trial_stage = raw(gen/n,OUT/(n+'.trial.raw'))
            pair_paths.extend([native_stage,trial_stage])
            stage = decode('meta',trial_stage)
            assert stage['permutation_hash']==h
            module = f"0x{stage['program_hash']:016x}_{stage['permutation_index']}.spv"
            assert sha(gen/module)==sha(NATIVE/module)
            linked.append(dict(meta=n,spv=module,pc=h in by_hash))
        run(OUT/'compare','layout','compute' if expected['compute'] else 'graphics', *pair_paths)
        keys[k]=linked
        if expected['compute'] and 'pipeline key' not in negatives:
            bad = bytearray(b.read_bytes())
            bad[8] ^= 1
            b.write_bytes(bad)
            run(OUT/'compare','key',a,b,reject='pipeline key')
        if not expected['compute'] and 'pipeline parameters' not in negatives:
            bad = bytearray(a.read_bytes())
            # Offset of the serialized Vulkan sample count, obtained from the effective ABI.
            offset = int(run(OUT/'compare','sample-offset',a,a))
            bad[offset] = 2 if bad[offset] == 1 else 1
            b.write_bytes(bad)
            run(OUT/'compare','key',a,b,reject='pipeline parameters')
    pkg = OUT/f'package-{trial}'
    run(sys.executable,E2/'scripts/t235_make_package.py',gen,pkg)
    run(E2/'out/t1102/reader',pkg)
native_intact()
assert len(keys)==87
summary=dict(translations=rows,keys=keys,negative=negatives,seeds=SEEDS,
             binding_sha256=sha(BASE/'compiler-binding.json'),GPU_validated=False)
(OUT/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
print(f'PASS 2 x {len(rows)} translations, {len(keys)} pipeline keys, negatives {negatives}')
