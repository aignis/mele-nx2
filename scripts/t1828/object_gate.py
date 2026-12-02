"""Validate already-built objects; SHT_NOBITS has size but no file bytes."""
from pathlib import Path
import hashlib,json,struct,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp-active');S=O.parent/'fast-memcmp'
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def elf(p):
 b=Path(p).read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];st=ss[h[13]];names=b[st[4]:st[4]+st[5]];return {names[s[0]:names.index(0,s[0])].decode():(s,b[s[4]:s[4]+s[5]] if s[1]!=8 else b'') for s in ss}
old,off,on=elf(S/'lift_dispatch.o'),elf(O/'OFF/lift_dispatch.o'),elf(O/'ON/lift_dispatch.o');compared=[];changed=[];rows=[]
for mode,value in [('ON',1),('OFF',0)]:
 receipt=read(O/mode/'lift_dispatch.o.receipt.json');assert receipt['object']['sha256']==sha(O/mode/'lift_dispatch.o');assert '-DME1_FAST_MEMCMP_DEFAULT='+str(value) in receipt['command']
 for x in receipt['sources']+receipt['headers']:assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 rows.append(dict(mode=mode,define=value,object_sha256=sha(O/mode/'lift_dispatch.o'),receipt_sha256=sha(O/mode/'lift_dispatch.o.receipt.json'),source_commit=receipt['sources'][0]['commit']))
for name,(hdr,data) in old.items():
 if hdr[2]&2 or (name.startswith('.rela') and not name.startswith('.rela.debug')):
  assert off[name][1]==data and off[name][0][5]==hdr[5],('OFF differs',name);compared.append(name)
  if on[name][1]!=data or on[name][0][5]!=hdr[5]:changed.append(name)
assert [name for name in changed if name.startswith('.text')]==['.text.lift_patch_imports'],changed
p=subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/isa-candidate-runner/templates/audit.py',str(O/'ON/lift_dispatch.o'),str(O/'ON/lift_dispatch.o.isa.json')],capture_output=True,text=True);(O/'ON/isa.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
r=read(O/'ON/lift_dispatch.o.isa.json');assert not r['prohibited'] and not r['observed_sme_sve']
(O/'object-binding.json').write_text(json.dumps(dict(objects=rows,default_off_allocated_and_relocations_identical=True,compared_sections=compared,opt_in_changed_sections=changed,isa_decoded_words=r['decoded_words'],nobits_comparison='type/size checked; no nonexistent file payload read'),indent=2)+'\n');print('OBJECT_BINDING_PASS',changed,'ISA',r['decoded_words'])
