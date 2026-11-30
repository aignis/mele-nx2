from pathlib import Path
import subprocess,json,os,hashlib
R=Path(__file__).resolve().parents[1];P=Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7');O=R/'out/t1174-compose/qemu';O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
def run(name,elf,args,env=None):
 cmd=['/usr/bin/qemu-aarch64-static','-cpu','max',str(elf),*map(str,args)]
 with (O/(name+'.log')).open('w') as f:v=subprocess.run(cmd,stdout=f,stderr=f,env=os.environ|(env or {}),timeout=180)
 rows.append(dict(name=name,command=cmd,elf_sha256=sha(elf),returncode=v.returncode,environment=env or {}));assert v.returncode==0,name
run('core',P/'core-replay.elf',[Path('/home/icasula/e1-t1174-cpp-batches/out/t1174-batch02-switch02/romfs/t1111'),O/'core-results','0'])
for mode in range(3):
 for kind in ['replay','publication']:run('prefix-'+kind+'-'+str(mode),P/('evidence/prefix/prefix-'+kind+'.elf'),[mode])
for kind in ['replay','publication']:run('prefix-'+kind+'-fallback',P/('evidence/prefix/prefix-'+kind+'.elf'),[2],{'T1134_DISABLE_RCPC':'1'})
run('prefix-off',P/'evidence/prefix/prefix-replay.elf',[0,0])
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',runs=rows,scope='Production object/adapter gates, 32 core states and4096 mutations, prefix4096 synthetic states per mode; no performance claim. Producer unit tests reused, not rerun.'),indent=2));print('QEMU PASS',len(rows))
