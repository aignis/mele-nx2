from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[2]
u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
with tempfile.TemporaryDirectory() as tmp:
 subprocess.run(['g++','-std=c++20','-O2','-pthread','-DVK_NO_PROTOTYPES','-I'+str(root/'renderer/switch_videocore/include'),'-I'+str(root/'runtime/switch/source'),'-I'+str(u/'externals/xxhash'),str(root/'tests/t478/phase0_test.cpp'),'-o',tmp+'/test'],check=True)
 subprocess.run([tmp+'/test'],check=True)
