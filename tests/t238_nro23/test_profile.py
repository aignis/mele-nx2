from pathlib import Path
import json,subprocess,os,fcntl,hashlib
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t238';E=T/'evidence';E.mkdir(exist_ok=True)
rows=json.loads(Path('/home/icasula/e2-t180-nro18/out/t180/commands.json').read_text())
c=next(x['command'] for x in rows if x['name']=='src__video_core__cache_storage.cpp.o')
incs=[x for x in c if x.startswith('-I') and not x.startswith('-I/opt/')]
incs.insert(0,'-I'+str(R/'renderer/switch_videocore/include'))
profile=Path('/home/icasula/e3-t235-evidence/control-cache/CUSA19500/2249272c7b7ea94dd3a77f8104548094172d458c84de0a4165380b6bdd60599a/profile-d32c2329314d78ea5aad8fa02cf09a68/generation-0/profile.bin')
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(E/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.returncode)
build='0123456789abcdef0123456789abcdef'
for arch,cc,cxx in [('pc','gcc','g++'),('arm','aarch64-linux-gnu-gcc','/home/icasula/e2-t238-toolchain/usr/bin/aarch64-linux-gnu-g++-13')]:
 run([cc,'-O2','-c',R/'runtime/switch/source/lift_session.c','-o',O/(arch+'-session.o')],arch+'-session')
 extra=[] if arch=='pc' else ['-B/usr/aarch64-linux-gnu/lib/','-L/usr/aarch64-linux-gnu/lib','-B/usr/aarch64-linux-gnu/bin/','-I/usr/aarch64-linux-gnu/include','-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-I/home/icasula/e2-t238-toolchain/usr/aarch64-linux-gnu/include/c++/13','-I/home/icasula/e2-t238-toolchain/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-L/home/icasula/e2-t238-toolchain/usr/aarch64-linux-gnu/lib']
 run([cxx,*extra,'-std=c++23','-O2','-static','-Wno-attributes',*incs,T/'profile_boot.cpp',O/(arch+'-session.o'),'-o',O/(arch+'-profile')],arch+'-compile')
 import tempfile
 root=Path(tempfile.mkdtemp(prefix=arch+'-runs-',dir=O))
 cmd=[O/(arch+'-profile'),root,build,profile]
 if arch=='arm':
  lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  cmd=['qemu-aarch64-static','-cpu','max',*cmd]
 run(cmd,arch+'-run')
 if arch=='arm':fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
 meta=next(root.rglob('f952-profile.tsv'));(E/(arch+'-profile.tsv')).write_bytes(meta.read_bytes())
 assert 'field\tShader::Profile.supports_shader_stencil_export' in meta.read_text()
print('PASS PC and QEMU exact profile write/read, native importer accept/reject, preserved first capture')
