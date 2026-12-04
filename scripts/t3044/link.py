"""Relink unchanged Russian game closure with the existing GCC15 no-SVE unwinder."""
from pathlib import Path
import subprocess,json,hashlib,os,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3044';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
U=R/'out/t2905/unwind-dw2.o';assert sha(U)=='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b';shutil.copy2(U,O/U.name)
base=json.loads((R/'out/t3021/receipt.json').read_text());rows=json.loads((R/'out/t3019/compiled-objects.json').read_text())
B=Path('/tmp/me1-build/t3044');B.mkdir(parents=True,exist_ok=True)
archive=R/'out/t3019/incremental-build.tar.zst';subprocess.run(['tar','-xf',str(archive),'-C',str(B)],check=True)
oldbuild='/home/icasula/me1-build/t3019/ru';newbuild=str(B/'ru')
def mapped(p):return Path(str(p).replace(oldbuild,newbuild))
for row in rows:assert sha(mapped(row['object']))==row['object_sha256'],row['object']
for p,h in base['selected'].items():assert sha(mapped(p))==h,p
cmd=base['command'].replace(oldbuild,newbuild).replace('/out/t3021/','/out/t3044/');cmd=cmd.replace('/aarch64-none-elf-g++ ','/aarch64-none-elf-g++ '+str(O/U.name)+' ',1)
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\ncd /tmp/me1-build/t3044/ru\n'+cmd+'\n');env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro'
p=subprocess.run(['bash',str(O/'run-link.sh')],capture_output=True,text=True,env=env);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
m=(O/'masseffect.map').read_text();assert str(O/U.name)in m and 'libgcc.a(unwind-dw2.o)'not in m
r=dict(task='T3044',status='LINKED_NORMALIZATION_PENDING',base='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',parent_candidate=base['artifacts']['masseffect-nx2.nro'],command=cmd,producer='out/t3019/full-receipt.json',objects_verified=len(rows),unwinder=dict(path=str(O/U.name),sha256=sha(U),origin='T2905 fork tools/t2905/gcc15, GCC15.2 DWARF AArch64 implementation; VG expression rejects explicitly instead of CNTD',license='GCC FSF GPL-3.0-or-later with Runtime Library Exception 3.1',selected_original_member='devkitA64 15.2.0 pic/libgcc.a(unwind-dw2.o)',selected_old_member_absent=True),gates={},artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['masseffect','masseffect.map']},limits=['795 game/SDK objects retained; source-object provenance remains partial.','DWARF expressions requiring SVE VG explicitly abort; no SVE-capable unwinding claim.','Independent review and ISA pending; no FTP or physical boot.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
s=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','5f5468a8:scripts/t3021/normalize.py'],text=True).replace('out/t3021','out/t3044');(O/'normalize.py').write_text(s);subprocess.run(['python3',str(O/'normalize.py')],check=True)
print('PASS relink: 795 objects retained, explicit no-SVE unwinder selected')
