"""Extract cross C++ headers/libraries in /tmp only; no package installation."""
from pathlib import Path
import subprocess,hashlib,json
W=Path('/tmp/me1-build/t1756-cross');W.mkdir(parents=True,exist_ok=True)
version='13.3.0-6ubuntu2~24.04.1cross1'
packages=list(W.glob('libstdc++-13-dev-arm64-cross_*.deb'))
if not packages:
 subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross='+version],cwd=W,check=True)
 packages=list(W.glob('libstdc++-13-dev-arm64-cross_*.deb'))
assert len(packages)==1
subprocess.run(['dpkg-deb','-x',str(packages[0]),str(W/'root')],check=True)
print(json.dumps({'package':packages[0].name,'sha256':hashlib.sha256(packages[0].read_bytes()).hexdigest(),'installed':False}))
