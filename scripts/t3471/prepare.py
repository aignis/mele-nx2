"""Prepare isolated SD and bounded invocation; never executes the NRO."""
import json,hashlib,shutil,os,shlex
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3471';O.mkdir(exist_ok=True);SD=O/'sdmc';SD.mkdir(exist_ok=True)
D=Path('V:/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100');G=D/'switch/me1/guest_image.bin';A=D/'ME1';S=R/'out/thor-console-saves-20261202'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def linux(p):return '/mnt/v/'+str(p).replace('\\','/').split(':/',1)[1]
nro=R/'out/t3457/T3457-JOINT-ME1.nro';assert sha(nro)=='24da1132807b6817baf1dc65cb46b7cacdb7f7735294e2729ee1d616697ad809'
isa=json.loads((R/'out/t3461/receipt.json').read_text());assert sha(nro)==isa['nro_sha256'];assert sha(R/'out/t3457/link-selection.json')==isa['selection_sha256']
assert G.is_file()and A.is_dir()and S.is_dir();assert (A/'BioGame/CookedOrbis').is_dir()
assert shutil.disk_usage('V:/').free>60*1024**3
me=SD/'me1';me.mkdir(exist_ok=True);(SD/'switch').mkdir(exist_ok=True)
shutil.copyfile(G,me/'guest_image.bin');assert sha(G)==sha(me/'guest_image.bin')
# Full isolated asset copy, no links into the source dump or save originals.
shutil.copytree(A,me/'ME1',dirs_exist_ok=True);shutil.copytree(S,me/'savedata',dirs_exist_ok=True)
files=[]
for src,dst,label in [(A,me/'ME1','assets'),(S,me/'savedata','save')]:
 for directory,_,names in os.walk(src,followlinks=True):
  for name in names:
   p=Path(directory)/name;q=dst/p.relative_to(src);assert q.is_file()and q.stat().st_size==p.stat().st_size
   row=dict(kind=label,source=str(p),staged=str(q),bytes=p.stat().st_size)
   if label=='save' or p.name=='LTCG-BioGame.elf':row['sha256']=sha(p);assert sha(q)==row['sha256']
   files.append(row)
# OFF is the default. Mode 3 config is consumed only after the real marker/transition.
(me/'overlay.cfg').write_text('hud=1\napm=0\nfps=60\nrefresh_ms=1000\nresolution=0\n')
(SD/'switch/me1-r0v3.cfg').write_text('3\n')
# Switch HID masks, not the overlay's compact internal enum. No scripted exit.
steps=[(0,0),(60000,0xb00),(61500,0),(62000,0x8000),(62500,0),(63000,0x8000),(63500,0),(64000,0x8000),(64500,0),(65000,1),(65500,0)]
(O/'input.txt').write_text(''.join(f'{ms} {buttons:x}\n'for ms,buttons in steps))
loader=R/'out/t2130-qemu/loader/src/hosrun';qemu='/usr/bin/qemu-aarch64-static'
cmd=['timeout','--signal=TERM','--kill-after=5s','240s',qemu,'-L','/usr/aarch64-linux-gnu',linux(loader),'--sdmc',linux(SD),linux(nro)]
env=dict(HOS_LOG_LEVEL='trace',HOS_INPUT_SCRIPT=linux(O/'input.txt'),HOS_ARGV='sdmc:/switch/T3457-JOINT-ME1.nro')
inputs=[dict(path=linux(p),sha256=sha(p))for p in [nro,loader,G,me/'guest_image.bin',me/'overlay.cfg',SD/'switch/me1-r0v3.cfg',O/'input.txt',R/'out/t3457/link-selection.json']]
for p in (R/'out/t2130-qemu/loader/shims').glob('*/*.so'):inputs.append(dict(path=linux(p),sha256=sha(p)))
receipt=dict(task='T3471',status='PREPARED_NOT_EXECUTED',command=cmd,environment=env,cwd=linux(O),inputs=inputs,files=files,asset_count=sum(x['kind']=='assets'for x in files),save_count=sum(x['kind']=='save'for x in files),asset_integrity='Full isolated copy; all sizes checked, ELF hashed; bulk assets have no full hash accreditation',save_integrity='Every source/staged save file hashed; selected save/camera/load remains unobserved',guest_image_compatibility='Imported dump image retained by hash; successful corpus startup not observed',external_limit_s=240,kill_grace_s=5,timeout_is_success=False,automatic_exit_observed=False,physical_context_complete=False,scene_ready=None,dependencies=['Effective six-core affinity: E1 work pending; retained runner previously aborts at T73','Compatible GPU presentation/readback for final NRO unaccredited: T3464/T3467; software graphics does not establish Vulkan compatibility'],required_observations=['Real config=51 mode=6 arm acceptance and three tickets','Real RV_FRAME C0..C3 and linked image/presentation','Writers closed without pending work, RUN_END and autonomous exit without external timeout','Exact-session joint reader accepts acquisition while physical context remains separately unknown'],limits=['Not NRO execution, no functional PASS, no fabricated producer outputs','HID times are relative to input shim initialization, not scene readiness; marker delivery must be observed','No scripted exit; rc=0 alone never proves automatic exit','The copied original saves must be loaded through real game/UI; no load-success claim'])
(O/'invocation.json').write_text(json.dumps(receipt,indent=2));(O/'run-command.sh').write_text('#!/bin/sh\nset -eu\ncd '+shlex.quote(linux(O))+'\nexec env '+shlex.join([k+'='+v for k,v in env.items()])+' '+shlex.join(cmd)+' > qemu.log 2>&1\n')
print('PREPARED assets',receipt['asset_count'],'saves',receipt['save_count'],'not executed',flush=True)
