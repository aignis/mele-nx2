from pathlib import Path
import subprocess, json, os, shutil, hashlib

R = Path(__file__).resolve().parents[2]
O = R / 'out/t324'
TARGET = '31-ME1-30-bootfloor-gc'
OLD = Path('/home/icasula/e2-t180-nro18')
E1_LIB_DIR = Path('/home/icasula/e1-t300-nro31/out/library-final')
EXPECTED_LIB_SHA = 'e7ecdf05ef9d95d13a50cf4e706b592a1664f8c13a452bfa62927e37bff9d476'

env = {
    **os.environ,
    'DEVKITPRO': '/opt/devkitpro',
    'DEVKITA64': '/opt/devkitpro/devkitA64',
    'PATH': '/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:' + os.environ['PATH'],
    'MALLOC_ARENA_MAX': '2',
}
(O / 'library').mkdir(parents=True, exist_ok=True)
source = O / 'library/libshadps4_videocore_sw2.a'
shutil.copyfile(E1_LIB_DIR / 'libshadps4_videocore_sw2.a', source)
shutil.copyfile(E1_LIB_DIR / 'manifest.json', R / 'tests/t324_nro31/evidence/library.json')
actual_sha = hashlib.sha256(source.read_bytes()).hexdigest()
assert actual_sha == EXPECTED_LIB_SHA, (actual_sha, EXPECTED_LIB_SHA)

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
print('NRO31_BUILT', flush=True)
