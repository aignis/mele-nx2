from pathlib import Path
import sys,re,hashlib,json,subprocess,csv,gzip,struct
from collections import Counter
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/dead-flags-pilot');B=O.parents[1];A=B/'127-cpu-jumptables/t1511'
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert (O/'off-generated/code_000.s').read_bytes()==(A/'generated/code_000.s').read_bytes()
sys.path.insert(0,'/home/icasula/e1-t1511-scan-exclusions/tools')
from macho_asm_to_elf import convert_line
sys.path.insert(0,'/home/icasula/e2-t1214-profiler/tests/t1205')
from transform import transform
from rewrite_flagm2 import rewrite
new=(O/'off-generated/code_000.s').read_text();new=new[new.index('.globl _fn_0x7b330\n'):].rstrip()+'\n\n'
new='\n'.join(convert_line(l) for l in new.splitlines())+'\n';new=re.sub(r'\bL_(?!fn_)([A-Za-z0-9_]+)',r'L_t1511_\1',new)
problems=[];new=rewrite(new,'_fn_0x7b330',Counter(),problems);assert not problems
assert new==(A/'function.elf.s').read_text()
inst,counts=transform(new);assert inst==(A/'function.profiled.s').read_text()
raw=(A/'code_008.s').read_text();assert raw.count(inst)==1
(O/'off-code_008.s').write_text(raw)
T=Path('/tmp/me1-build/t1783');T.mkdir(exist_ok=True,parents=True)
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c','-mcpu=cortex-a78c+crypto',str(O/'off-code_008.s'),'-o',str(T/'off-code_008.o')]
r=subprocess.run(cmd,capture_output=True,text=True);(O/'off-compile.log').write_text(r.stdout+r.stderr);assert r.returncode==0
original=(T/'off-code_008.o').read_bytes();assert original==(B/'127-cpu-jumptables/objects/code_008.o').read_bytes(),'OFF object mismatch'
rows=[]
with gzip.open(B/'barriers133/stack/offsets.tsv.gz','rt') as f:
 for row in csv.DictReader(f,delimiter='\t'):
  if row['object']=='code_008.o':rows.append(row)
mut=bytearray(original)
for row in rows:
 off=int(row['file_offset_hex'],16);assert struct.unpack_from('<I',mut,off)[0]==int(row['old_word_hex'],16);struct.pack_into('<I',mut,off,0xd503201f)
effective=B/'barriers133/stack/objects/code_008.o';assert bytes(mut)==effective.read_bytes()
frozen=json.loads((O.parent/'N02-indirect-counter/frozen-inputs.json').read_text());entry=[x for x in frozen if x['path'].endswith('/code_008.o')];assert len(entry)==1 and entry[0]['sha256']==h(effective)
result=dict(task='T1783',status='PASS_OFF_EXACT_N02',raw_generated_sha256=h(O/'off-generated/code_000.s'),elf_slice_sha256=hashlib.sha256(new.encode()).hexdigest(),profiled_slice_sha256=hashlib.sha256(inst.encode()).hexdigest(),original_object_sha256=h(T/'off-code_008.o'),effective_N02_object=entry[0],N01_DMB_patches_preserved=len(rows),compile_command=cmd,profile=counts,hooks_unchanged=True)
(O/'off-gate.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
