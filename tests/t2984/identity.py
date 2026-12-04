from pathlib import Path
import sys,hashlib,json,subprocess,re
out=Path(sys.argv[1]);sys.path.insert(0,'/mnt/v/masseffect/me1-sw2/out/t2941')
from ps4elf import PS4Executable
elf=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/LTCG-BioGame.elf');p=PS4Executable(elf)
assert p.rep.sha256=='e6e610e7d4497e9b7867e9ca8288394499fba9cf7a9aed3c7bbeeca06bfa978b'
start=0x8e7e90
asm=Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources/code_173.s').read_text();end=int(re.search(r'\.globl _fn_0x([0-9a-f]+)',asm[asm.index('_fn_0x8e7e90:')+20:])[1],16)
seg=next(s for s in p.rep.segments if s.p_type==1 and s.p_vaddr<=start<s.p_vaddr+s.p_filesz)
image=Path('/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin').read_bytes()
a=image[start:end]
actual=p.data.find(a);assert actual>=0 and p.data.find(a,actual+1)==-1
assert actual-(seg.p_offset+start-seg.p_vaddr)==0xd130 # packed-origin canonical ELF displacement
assert p.data[actual:actual+len(a)]==a
(out/'helper.bin').write_bytes(a)
r=subprocess.run(['objdump','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+str(start),str(out/'helper.bin')],capture_output=True,text=True,check=True);(out/'helper-x86.txt').write_text(r.stdout)
sha=lambda b:hashlib.sha256(b).hexdigest()
chunk=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated/chunk_173.cpp').read_text();body=chunk[chunk.index('case 0x8e7e90ULL:'):chunk.index('case 0x'+format(end,'x')+'ULL:')];assert body in (out/'source/tree.cpp').read_text()
proof=dict(task='T2984',elf_sha256=p.rep.sha256,start=hex(start),end=hex(end),bytes=len(a),elf_image_equal=True,actual_elf_offset=hex(actual),nominal_elf_offset=hex(seg.p_offset+start-seg.p_vaddr),unique_full_function_match=True,bytes_sha256=sha(a),emitted_slice_sha256=sha(body.encode()),emitted_slice_identical=True,origin='T2873 existing C++ emitter; PS4Recomp frontend / SwAR semantics lineage as recorded in T2873; game ELF proprietary, unpublished')
(out/'helper-identity.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
