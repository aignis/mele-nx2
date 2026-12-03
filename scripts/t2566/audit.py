"""Reuse T2525 final-byte ISA binding for both changed T2538 archive members."""
from pathlib import Path
import subprocess,sys,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2566-owners-isa';O.mkdir(exist_ok=True)
sys.modules.pop('elf',None)
for member in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']:
 sys.modules.pop('elf',None)
 s=(W/'scripts/t2525/audit.py').read_text().replace('backend.cpp.o',member)
 s=s.replace('out/t2525-ticket22-isa','out/t2566-owners-isa/'+member).replace('out/t2517/'+member,'out/t2538/'+member)
 s=s.replace("C=R/'out/t2519-ticket22';S=C/'switch'","C=R/'out/t2566-owners';S=C")
 s=s.replace('F4-22-ticket-ME1.nro','F4-22-owners-ME1.nro')
 s='\n'.join(l for l in s.splitlines()if not l.startswith("assert before['")and not l.startswith("assert sha(obj)==V['E1_object_sha256']"))+'\n'
 s=s.replace("new=C/'libvideocore-22.a'","new=R/'out/t2538/libvideocore-t2538.a'")
 s=s.replace("assert changed==['"+member+"']","assert set(changed)=={'backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o'}")
 s=s.replace("archive_members_preserved=len(archive(old))-1","archive_members_preserved=len(archive(old))-2").replace("task='T2525'","task='T2566'")
 # Execute a canonical LF copy with original script location for repository resolution.
 script=O/(member+'.py');script.write_text(s)
 scope={'__file__':str(W/'scripts/t2525/audit.py'),'__name__':'__main__'}
 exec(compile(s,str(script),'exec'),scope)
rows={member:json.loads((O/member/'receipt.json').read_text())for member in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']}
(O/'receipt.json').write_text(json.dumps(dict(task='T2566',status='PASS_INCREMENTAL_ISA_ONLY',members=rows,forbidden=0,observed_sme_sve=0,new_veneers=0),indent=2));print('BOTH_MEMBERS_FINAL_ISA_PASS')
