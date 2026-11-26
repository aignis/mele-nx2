import subprocess,json,pathlib,sys,shutil,hashlib
r=pathlib.Path(__file__).resolve().parents[2];out=pathlib.Path('/home/icasula/e1-t408-nro40');out.mkdir(exist_ok=True)
base=pathlib.Path('/home/icasula/e1-t400-39b/libshadps4_videocore_sw2.a');assert hashlib.sha256(base.read_bytes()).hexdigest()=='15aaa585d939ff323b075b1afbe528d845ad740e803feb12c794ddc6fb11dd8e'
inc=out/'include';inc.mkdir(exist_ok=True)
for x in ['t8_dirty_scanner.h','t8_guest_memory.h']:shutil.copyfile(r/'renderer/switch_videocore/include'/x,inc/x)
m=json.loads(pathlib.Path('/home/icasula/e1-t400-build39a/manifest.json').read_text());c0=m['objects'][0]['command'];flags=c0[1:c0.index('-c')]
# Earlier receipt points at a different worktree; prefer the task's source and headers.
flags.insert(0,'-I'+str(inc));flags.insert(1,'-I'+str(r/'runtime/switch/source'));flags.insert(2,'-I'+str(r/'renderer/switch_videocore/diagnostics'));flags[flags.index('-include')+1]=str(inc/'t8_guest_memory.h')
objs=[]
for kind in ['buffer_cache/buffer.cpp','buffer_cache/buffer_cache.cpp']:
 name='src__video_core__'+kind.replace('/','__')+'.o';obj=out/name;src=r/'renderer/switch_videocore/nro32/src/video_core'/kind
 with (out/(name+'.log')).open('w') as f:subprocess.run([c0[0],*flags,'-c',str(src),'-o',str(obj)],stdout=f,stderr=f,check=True)
 objs.append(obj)
lib=out/base.name;shutil.copyfile(base,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';subprocess.run([ar,'r',str(lib),*map(str,objs)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
names=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert len(names)==len(set(names));symbols=subprocess.check_output([nm,'-A',str(lib)],text=True)
for sym in ['t290_memory_sample','t33_bink_read','lift_vc_present']:
 assert len([x for x in symbols.splitlines() if x.endswith(' T '+sym)])==1,sym
for obj in objs:assert subprocess.check_output([ar,'p',str(lib),obj.name])==obj.read_bytes()
print('PASS archive',hashlib.sha256(lib.read_bytes()).hexdigest(),flush=True)
