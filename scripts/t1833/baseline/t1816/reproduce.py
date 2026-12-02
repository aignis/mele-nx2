from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp'); B=Path('/tmp/me1-build/t1816');B.mkdir(parents=True,exist_ok=True)
j=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/hle-indexed-133/reproduction.json').read_text());cmd=j['command'];cmd=cmd[:cmd.index('-c')]
# Provider dispatch was compiled in its own source tree before the generated shim overrides.
src=Path('/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source/lift_dispatch.c'); obj=Path('/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1/lift_dispatch.o')
cmd=[x for x in cmd if x not in ['-I/home/icasula/e2-t1476-compose125/runtime/switch/source','-I/mnt/v/masseffect/me1-sw2/out/122-savedata-real/source']]
cmd+=['-c',str(src),'-o',str(B/'off.o')];p=subprocess.run(cmd,cwd=src.parents[3],capture_output=True,text=True);(O/'off-reproduction.log').write_text(p.stdout+p.stderr)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r={'returncode':p.returncode,'command':cmd,'source_sha256':sha(src),'parent_sha256':sha(obj)}
if p.returncode==0:
 # Ignore debug source paths, retain symbols and relocation records in comparison.
 oc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy'
 for name,path in [('parent',obj),('off',B/'off.o')]:subprocess.run([oc,'--strip-debug',str(path),str(B/(name+'.nodebug.o'))],check=True)
 r.update(actual_sha256=sha(B/'off.o'),stripped_parent_sha256=sha(B/'parent.nodebug.o'),stripped_off_sha256=sha(B/'off.nodebug.o'))
 r['exact_allocated_and_relocations']=r['stripped_parent_sha256']==r['stripped_off_sha256']
(O/'off-reproduction.json').write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items() if k!='command'})
