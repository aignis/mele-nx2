from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[1];O=R/'out/t276/library-final';p=O/'manifest.json';m=json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
x=next(x for x in m['objects'] if x['source'].endswith('/buffer_cache/buffer.cpp'))
with (O/'buffer-refresh.log').open('w') as f:subprocess.run(x['command'],stdout=f,stderr=f,check=True)
obj=Path(x['command'][-1]);x['object_sha256']=sha(obj);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=O/'libshadps4_videocore_sw2.a';subprocess.run([ar,'r',str(lib),str(obj)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
m['archive_sha256']=sha(lib);m['headers']={p.name:sha(p) for p in (R/'renderer/switch_videocore/diagnostics').glob('*.h')};p.write_text(json.dumps(m,indent=2));print('PASS refreshed retry diagnostics',m['archive_sha256'])
