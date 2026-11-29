from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

root = Path(__file__).resolve().parents[2]
tests = root/'tests/t1132'
includes = ['-I'+str(root/'runtime/switch/source'), '-I'+str(root/'renderer/switch_videocore/diagnostics')]
with TemporaryDirectory() as out:
    for cmd in [
        ['cc','-std=gnu11','-ffunction-sections','-fdata-sections',*includes,'-c',tests/'writer.c','-o','writer.o'],
        ['g++','-std=c++17','-O1','-g','-fsanitize=address,undefined',*includes,tests/'persist.cpp',
         'writer.o','-Wl,--gc-sections,--wrap=write,--wrap=fsync','-o','test'],
        ['./test']
    ]:
        subprocess.run(cmd,cwd=out,check=True)
