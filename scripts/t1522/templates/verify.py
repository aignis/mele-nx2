from pathlib import Path
import struct,json,hashlib,subprocess,shutil,re,collections
root=Path('/mnt/v/masseffect/me1-sw2/out'); src=root/'126-jumptable-savedata-prepared'; out=root/'126-jumptable-savedata-isa'; out.mkdir(exist_ok=True)
def dump(n,v): (out/n).write_text(json.dumps(v,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
elf=src/'126-jumptable-savedata-ME1-nx2.elf'; nro=src/'126-jumptable-savedata-ME1.nro'; ident=json.loads((src/'identity-effective.json').read_text()); before={p.name:sha(p) for p in (elf,nro)}
assert before[nro.name]=='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
assert before[elf.name]==ident['ELF']['sha256'] and before[nro.name]==ident['NRO']['sha256']
assert subprocess.check_output(['git','-C','/home/icasula/e2-t1497-compose126','rev-parse','HEAD'],text=True).strip()==ident['composition_commit']
manifest=(src/'SHA256SUMS').read_text()
manifest_before={}
for line in manifest.splitlines():
 expected,relative=line.split(None,1); item=src/relative.lstrip('*'); assert sha(item)==expected,relative; manifest_before[relative]=expected
shutil.copy2(root/'125-indirect-savedata-isa/audit.py',out/'audit.py')
with (out/'isa.log').open('w') as log: subprocess.run(['python3',str(out/'audit.py'),str(elf),str(out/'isa.json')],stdout=log,stderr=subprocess.STDOUT,check=True)
b=elf.read_bytes(); h=struct.unpack_from('<16sHHIQQQIHHHHHH',b); phoff,shoff=h[5],h[6]; phsize,phnum,shsize,shnum,shstr=h[9:14]
sections=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*shsize) for i in range(shnum)]
ns=sections[shstr]; names=b[ns[4]:ns[4]+ns[5]]
def cstr(buf,i): return buf[i:buf.index(0,i)].decode()
def name(s): return cstr(names,s[0])
syms={}
for s in sections:
 if s[1]==2:
  st=sections[s[6]]; strings=b[st[4]:st[4]+st[5]]
  for o in range(s[4],s[4]+s[5],s[9]):
   n,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,o)
   if n: syms[cstr(strings,n)]=(val,size,idx)
coverage=[]; counts=collections.Counter(); hits=[]
# Reproduce the accredited raw sweep patterns, with explicit cntd mask and forbidden system-register words.
for s in sections:
 if not s[2]&4: continue
 assert s[5]%4==0
 coverage.append(dict(name=name(s),bytes=s[5],words=s[5]//4,aligned=True))
 for i,(w,) in enumerate(struct.iter_unpack('<I',b[s[4]:s[4]+s[5]])):
  if (w&0xffffffe0)==0x04e0e3e0 or w in (0xd503447f,0xd503467f,0x04305a10) or (w&0xfffffff0)==0xe1206200 or (w&0xffffffe0) in (0xd53bd040,0xd53be040,0xd53b4240,0xd53bd0a0) or w==0xd500401f:
   counts[hex(w)]+=1
   if w!=0xd500401f: hits.append(dict(address=hex(s[3]+i*4),word=hex(w)))
audit=json.loads((out/'isa.json').read_text()); cov=dict(sections=coverage,expected_words=sum(s['words'] for s in coverage),decoded_instruction_words=audit['decoded_words'],raw_all_executable_words=sum(s['words'] for s in coverage),full_disassembly_no_filters=True,note='Raw sweep includes embedded data; disassembly follows ELF mapping symbols.')
dump('coverage.json',cov); dump('raw-word-scan.json',dict(words=cov['expected_words'],pattern_counts=counts,hits=hits))
def bytesat(addr,n):
 for s in sections:
  if s[3]<=addr and addr+n<=s[3]+s[5] and s[1]!=8: return b[s[4]+addr-s[3]:s[4]+addr-s[3]+n]
 raise AssertionError(hex(addr))
guardaddr=syms['__aarch64_have_sme'][0]; assert bytesat(guardaddr,1)==b'\0'
segs=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*phsize) for i in range(phnum)]
seg=next(p for p in segs if p[0]==1 and p[3]<=guardaddr<p[3]+p[6]); assert seg[1]==4
proof=[]
for sym in ('__arm_za_disable','__arm_tpidr2_save'):
 addr,size,_=syms[sym]; words=struct.unpack('<III',bytesat(addr,12)); adrp,ldrb,cbz=words
 assert adrp&0x9f00001f==0x9000000e and ldrb&0xffc003ff==0x394001ce and cbz&0xff00001f==0x3400000e
 imm=((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2); imm=imm-(1<<21) if imm&(1<<20) else imm
 loaded=(addr&~4095)+(imm<<12)+((ldrb>>10)&4095); assert loaded==guardaddr
 offset=(cbz>>5)&0x7ffff; offset=offset-(1<<19) if offset&(1<<18) else offset
 target=addr+8+offset*4; assert bytesat(target,4)==struct.pack('<I',0xd65f03c0)
 proof.append(dict(symbol=sym,entry=hex(addr),guard_address=hex(loaded),branch_to_ret=hex(target)))
 with (out/(sym+'.dis')).open('w') as f: subprocess.run(['/usr/bin/llvm-objdump-19','-d','--start-address='+str(addr),'--stop-address='+str(addr+size),str(elf)],stdout=f,check=True)
assert not audit['prohibited'] and len(audit['observed_sme_sve'])==20
assert all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in audit['observed_sme_sve'])
assert counts['0x4e0e3f0']==1 and sum(v for k,v in counts.items() if int(k,16)&0xffffffe0==0x04e0e3e0)==1
n=nro.read_bytes(); size=struct.unpack_from('<I',n,0x18)[0]; assert n[size:size+4]==b'ASET'
assets=struct.unpack_from('<IIQQQQQQ',n,size); iconoff,iconsize,nacpoff,nacpsize,romoff,romsize=assets[2:]; assert iconsize==romsize==0 and nacpsize==16384
(out/'nacp').write_bytes(n[size+nacpoff:size+nacpoff+nacpsize]); subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(out/'converted.nro'),'--nacp='+str(out/'nacp')],check=True)
assert (out/'converted.nro').read_bytes()==n
assert before=={p.name:sha(p) for p in (elf,nro)}
assert manifest==(src/'SHA256SUMS').read_text()
assert all(sha(src/relative.lstrip('*'))==expected for relative,expected in manifest_before.items())
dump('input-manifest.json',dict(status='PASS',files=len(manifest_before),unchanged_after_audit=True,sha256=sha(src/'SHA256SUMS')))
dump('binding.json',dict(status='PASS',entire_conversion_equal=True,nro_sha256=before[nro.name],elf_sha256=before[elf.name]))
dump('result.json',dict(task='T1506 (ISA completa del 126)',status='PASS',delivery=str(out),commit=ident['composition_commit'],build=ident['build_id'],binding=json.loads((out/'binding.json').read_text()),coverage=cov,unguarded_unwinder_cntd=0,isa_exception_active=False,remaining_conditional_observations=20,guard=dict(symbol='__aarch64_have_sme',address=hex(guardaddr),value=0,segment_flags=seg[1],readonly=True),guard_proofs=proof,candidate_modified=False,candidate_recompiled=False,auditor_sha256=sha(out/'audit.py'),accredited_auditor_sha256=sha(root/'125-indirect-savedata-isa/audit.py')))
r=json.loads((out/'result.json').read_text()); r['auditor_note_clarification']='Legacy auditor note preserved verbatim; five historical unwinder cntd absent. Sole remaining cntd is in readonly-zero guarded helper.'; r['input_manifest']=json.loads((out/'input-manifest.json').read_text()); dump('result.json',r)
(out/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(out.iterdir()) if p.is_file() and p.name!='SHA256SUMS'))
print('PASS',json.dumps(cov),before)
