from pathlib import Path
import subprocess, json, os, shutil, hashlib

R = Path(__file__).resolve().parents[2]
O = R / 'out/t305'
TARGET = '30-ME1-29-budget-gc'
OLD = Path('/home/icasula/e2-t180-nro18')
env = {
    **os.environ,
    'DEVKITPRO': '/opt/devkitpro',
    'DEVKITA64': '/opt/devkitpro/devkitA64',
    'PATH': '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + os.environ['PATH'],
    'MALLOC_ARENA_MAX': '2',
}
O.mkdir(parents=True, exist_ok=True)
source = O / 'library/libshadps4_videocore_sw2.a'
manifest = json.loads((R / 'tests/t305_nro30/evidence/library.json').read_text())
assert hashlib.sha256(source.read_bytes()).hexdigest() == manifest['archive_sha256']

for item in Path('/home/icasula/e2-t200-nro19/out').iterdir():
    if item.name != 't200' and not (R / 'out' / item.name).exists():
        (R / 'out' / item.name).symlink_to(item.resolve(), target_is_directory=item.is_dir())

build = R / 'runtime/switch' / ('build-' + TARGET)
build.mkdir(exist_ok=True)
shutil.copyfile(OLD / 'runtime/switch/build-18-ME1-17-cache-diagnostics/filelist.txt', build / 'filelist.txt')

cmd = [
    'make', '-f', 'Makefile.runtime-lift', '-j2',
    'GFX=1', 'GFX_BACKEND=videocore', 'GFX_TARGET=' + TARGET,
    'ME1_AUDIO=1', 'HEAP=1', 'NORING=1', 'ME1_NATIVE_2CORE=1', 'T73_SIX_CORE=1',
    'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1',
    'VIDEOCORE_LIB=' + str(source),
    'SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp',
]
(O / 'make-command.json').write_text(json.dumps(cmd, indent=2) + '\n')
with (O / 'build.log').open('w') as f:
    p = subprocess.run(cmd, cwd=R / 'runtime/switch', env=env, stdout=f, stderr=subprocess.STDOUT)
(O / 'build-exit.json').write_text(json.dumps(dict(returncode=p.returncode)) + '\n')
assert p.returncode == 0, (O / 'build.log').read_text()[-2000:]
print('NRO30_BUILT', flush=True)
