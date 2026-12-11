"""Replace only the new backend member; Liverpool and 185 archive members retained."""
from pathlib import Path
import subprocess,json,shutil,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2567';M=W/'metadata/tasks/T2567';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=R/'out/t2538/libvideocore-t2538.a';new=R/'out/t2567-final/libvideocore-t2567.a';new.parent.mkdir(exist_ok=True);assert not new.exists();shutil.copyfile(old,new)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(new),str(O/'backend.cpp.o')],check=True)
r=json.loads((W/'metadata/tasks/T2560/recipe.json').read_text());r['candidate']='out/t2567-final/libvideocore-t2567.a';r['candidate_sha256']=sha(new);r['compiled_backend']=json.loads((O/'objects.json').read_text())
r['objects']['objects']=[r['compiled_backend']['objects'][0]]+[x for x in r['objects']['objects']if x['member']!='backend.cpp.o']
r['limits']+=['T2567 backend counters only; CP producer uses inherited T633 SPSC queue, shared 256 batch/8MiB budget; missing telemetry invalidates comparison windows','No wait percentage measured physically yet; >50% directs next task to live indirect copying, not another diagnostic variant']
for src,name in [(O/'backend.cpp.o.receipt.json','backend.cpp.o.receipt.json'),(O/'bank/qemu.json','qemu.json')]:shutil.copyfile(src,M/name)
(M/'recipe.json').write_text(json.dumps(r,indent=2))
s=(W/'scripts/t2566/compose.py').read_text().replace('metadata/tasks/T2560/recipe.json','metadata/tasks/T2567/recipe.json').replace('out/t2566-owners','out/t2567-final-owners').replace('metadata/tasks/T2538/qemu.json','metadata/tasks/T2567/qemu.json').replace('out/t2538/bank/bank-arm64','out/t2567/bank/bank-arm64').replace("task='T2566'","task='T2567'")
exec(compile(s,str(W/'scripts/t2566/compose.py'),'exec'),{'__file__':str(W/'scripts/t2566/compose.py')})
