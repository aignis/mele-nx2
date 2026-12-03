"""Compile selected flip units from one committed snapshot with dependency receipts."""
from pathlib import Path
import hashlib, io, json, shutil, subprocess, sys, tarfile

W = Path(__file__).resolve().parents[2]
P = Path('/mnt/v/masseffect/me1-sw2')
B = Path('/tmp/me1-build/t2595')
S = B / 'source'
O = P / 'out/t2595'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
for p in ['/mnt/c', '/mnt/v', '/tmp']:
    assert shutil.disk_usage(p).free > 40 * 1024**3, p
for p in [S, O, B / 'objects']:
    p.mkdir(parents=True, exist_ok=True)
G=['git','--git-dir='+str(P/'.git')]
commit = subprocess.check_output(G+['rev-parse','entrega/2600-f4-22-flip'],text=True).strip()
assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(G+['show',commit+':scripts/t2595/build.py'])
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output([
        *G, 'archive', commit, 'renderer/base133', 'runtime',
        'scripts/t1987', 'scripts/t2004', 'scripts/t2512', 'scripts/t2538', 'scripts/t2567']))) as t:
    t.extractall(S, filter='data')
for gp in ['video_core/texture_cache/texture_cache.h', 'video_core/amdgpu/liverpool.h', 'video_core/renderer_vulkan/vk_rasterizer.h']:
    p = S / 'header-overlay' / gp
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(S / 'renderer/base133/base' / gp, p)
sys.path.insert(0, str(S / 'scripts/t1987'))
from compile_with_receipt import compile_with_receipt
units = sys.argv[1:]
assert units, 'Specify changed object names only'
rows = [r for r in read(O/'objects.json')['objects'] if r['member'] not in units]
for name in units:
    renderer = name == 'backend.cpp.o'
    old = read(W / 'metadata/tasks/T2567/backend.cpp.o.receipt.json' if renderer else P / 'out/t2309-f3' / (name + '.receipt.json'))
    cmd = [x.replace('/tmp/me1-build/t2567/source', str(S)).replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source', str(S)) for x in old['command']]
    obj = B / 'objects' / name
    dep = B / 'objects' / (name + '.d')
    cmd[cmd.index('-o') + 1] = str(obj)
    cmd[cmd.index('-MF') + 1] = str(dep)
    src = Path(cmd[cmd.index('-c') + 1])
    assert src.is_relative_to(S), src
    probe = cmd.copy()
    probe[probe.index('-c')] = '-M'
    probe[probe.index('-o') + 1] = str(B / 'dependencies.txt')
    p = subprocess.run(probe, cwd=B, capture_output=True)
    assert p.returncode == 0, p.stderr.decode()[-3000:]
    deps = dep.read_text().replace('\\\n', ' ').split(':', 1)[1].split()
    before = {p: sha(p) for p in deps if Path(p).is_file()}
    headers = [(Path(p).relative_to(S).as_posix().replace('header-overlay/', 'renderer/base133/base/'), p) for p in before if Path(p).is_relative_to(S) and p != str(src)]
    rec = O / (name + '.receipt.json')
    receipt, rc, stdout, stderr = compile_with_receipt(
        object_path=str(obj), object_name=name, receipt_path=str(rec), command=cmd,
        source_repo=str(P), source_commit=commit, sources=[(src.relative_to(S).as_posix(), str(src))],
        headers=headers, depfile=str(dep), depfile_repo_root=str(S))
    (O / (name + '.log')).write_text(stdout + stderr)
    assert rc == 0, stderr[-3000:]
    assert all(sha(p) == h for p, h in before.items())
    assert all(x['git_blob_sha256'] == x['sha256_before'] == x['sha256_after'] for x in receipt['sources'] + receipt['headers'])
    shutil.copyfile(obj, O / name)
    rows.append(dict(member=name, path=str(O/name), sha256=sha(O/name), receipt=str(rec), receipt_sha256=sha(rec)))
    print('PASS compiled', name, flush=True)
(O / 'objects.json').write_text(json.dumps(dict(task='T2595', source_commit=commit, objects=rows), indent=2))
