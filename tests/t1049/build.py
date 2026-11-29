from pathlib import Path
import subprocess,json,shutil,hashlib,tempfile
R=Path(__file__).resolve().parents[2];O=R/'out/t1049';O.mkdir(parents=True,exist_ok=True)
BASE=Path('/home/icasula/e1-t992-import-rescan/out/t992');OLD=Path('/home/icasula/e3-t881-graphics72/out/t881')
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';NAME='src__video_core__texture_cache__texture_cache.cpp.o'
SRC='video_core/texture_cache/texture_cache.cpp';REL='renderer/switch_videocore/nro32/src/'+SRC
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def free():
 n=int(subprocess.check_output(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','(Get-PSDrive C).Free'],text=True).strip());assert n>=20*1024**3;return n
before=free();delivery=json.loads((BASE/'delivery.json').read_text());v=delivery['variants']['control-full'];lib=Path(v['library']);assert sha(lib)==v['sha256']
# Control85 uses this exact tree and archive, not probe86 or instrumentation87.
manifest=json.loads((BASE/'source-tree.json').read_text());assert all(sha(BASE/'tree'/k)==h for k,h in manifest.items())
original=subprocess.check_output(['git','-C',str(R),'show','75213b85:'+REL]);assert original==(BASE/'tree'/SRC).read_bytes()
tree=O/'tree'
if not tree.exists():shutil.copytree(BASE/'tree',tree,symlinks=True)
shutil.copy2(R/REL,tree/SRC)
cmd=json.loads((OLD/(NAME+'.json')).read_text())
def remap(x):return x.replace(str(OLD/'tree'),str(tree))
cmd=[remap(x) for x in cmd];cmd[1:1]=['-DT8_HASH_DEFAULT=T8_HASH_FULL','-DT992_IMPORT_RESCAN=0']
cmd[cmd.index('-o')+1]=str(O/NAME);cmd[cmd.index('-MF')+1]=str(O/(NAME+'.d'))
(O/(NAME+'.json')).write_text(json.dumps(cmd,indent=2))
with (O/'build.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
deps=(O/(NAME+'.d')).read_text().replace(chr(92)+chr(10),' ').split()[1:];dep_hash={p:sha(Path(p)) for p in deps}
assert all(not ('/tree/' in p) or Path(p).is_relative_to(tree) for p in deps)
(O/'dependencies.json').write_text(json.dumps(dep_hash,indent=2))
archive=O/lib.name;shutil.copy2(lib,archive);subprocess.run([AR,'r',str(archive),str(O/NAME)],check=True);subprocess.run([AR,'s',str(archive)],check=True)
names=subprocess.check_output([AR,'t',str(archive)],text=True).splitlines();assert names==list(v['members'])
with tempfile.TemporaryDirectory(dir=O) as tmp:
 subprocess.run([AR,'x',str(archive)],cwd=tmp,check=True);members={n:sha(Path(tmp)/n) for n in names}
 assert [n for n in names if members[n]!=v['members'][n]]==[NAME]
 assert members[NAME]==sha(O/NAME)
manifest_new={str(p.relative_to(tree)):sha(p) for p in tree.rglob('*') if p.is_file()};assert [k for k in manifest if manifest[k]!=manifest_new[k]]==[SRC]
(O/'source-tree.json').write_text(json.dumps(manifest_new,indent=2))
(O/'receipt.json').write_text(json.dumps(dict(task='T1049',base_commit='75213b85cd2f0cec4d5dc0e68952e5836a417e74',base_library=str(lib),base_sha256=sha(lib),library_sha256=sha(archive),members=members,rebuilt=[NAME],inherited=len(names)-1,source_delta=[SRC],source_sha256=sha(R/REL),hash_mode='HASH_FULL',probe_enabled=False,physical_validation=False,free_before=before,free_after=free()),indent=2)+'\n')
print('PASS library: one rebuilt member,',len(names)-1,'identical inherited members; HASH_FULL; probe disabled',flush=True)
