from pathlib import Path
import subprocess,urllib.request,os,sys,hashlib,json
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);asset=Path(sys.argv[2]);src=Path(__file__).resolve().parent
assert hashlib.sha256(asset.read_bytes()).hexdigest()=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b'
url='https://www.radgametools.com/down/Bink/BinkLinuxPlayer.7z'
urllib.request.urlretrieve(url,bank/'BinkLinuxPlayer.7z')
# Ubuntu package extracted locally; no system installation.
subprocess.run(['apt-get','download','7zip'],cwd=bank,check=True)
for p in bank.glob('7zip*.deb'):subprocess.run(['dpkg-deb','-x',str(p),str(bank/'deps')],check=True)
subprocess.run([str(bank/'deps/usr/lib/7zip/7z'),'x','-y','-pRAD','-o'+str(bank/'linux'),str(bank/'BinkLinuxPlayer.7z')],check=True)
player=bank/'linux/BinkPlayer64';player.chmod(0o755)
subprocess.run(['clang-19','-shared','-fPIC',str(src/'rgb_hook.c'),'-ldl','-o',str(bank/'hook.so')],check=True)
env=os.environ.copy();env.update(DISPLAY=':186',LD_PRELOAD=str(bank/'hook.so'),LIBGL_ALWAYS_SOFTWARE='1')
with (bank/'xvfb.log').open('w') as xf:
 x=subprocess.Popen(['Xvfb',':186','-screen','0','3200x1800x24','-ac','-nolisten','tcp'],stdout=xf,stderr=xf)
 try:
  import time;time.sleep(1)
  with (bank/'radindex.log').open('w') as f:subprocess.run([str(player),str(asset),'-a','-n'],env=env,stdout=f,stderr=f,check=True,timeout=20)
 finally:x.terminate();x.wait()
print((bank/'radindex.log').read_text())
