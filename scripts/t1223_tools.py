"""Record exact runtime84 LTO compiler, plugin and linker identities."""
from pathlib import Path
import subprocess
from t1223_prepare import O,T,sha,write
r={}
for name in ['gcc','g++','gcc-ar','gcc-ranlib','ld','ar','nm','lto-dump']:
 p=Path(T+name);z=subprocess.run([str(p),'--version'],text=True,capture_output=True);r[name]=dict(path=str(p),resolved=str(p.resolve()),sha256=sha(p),version=z.stdout[:900],returncode=z.returncode)
for name in ['liblto_plugin.so','lto1','collect2','lto-wrapper']:
 p=Path('/opt/devkitpro/devkitA64/libexec/gcc/aarch64-none-elf/15.2.0')/name;r[name]=dict(path=str(p),sha256=sha(p))
r['gcc_configuration']=subprocess.run([T+'gcc','-v'],text=True,capture_output=True).stderr
write(O/'tools.json',r)
