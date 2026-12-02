"""Read-only ELF extraction and isolated QEMU equivalence. Does not select/apply production sites."""
from pathlib import Path
import struct,hashlib,json,subprocess,shutil,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2070-pf-range-equivalence');W=Path('/tmp/me1-build/t2070');O.mkdir(exist_ok=True);W.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
P=Path('/mnt/v/masseffect/me1-sw2/out/t1992-f1a/F1a-quota-no-profiler-ME1-nx2.elf');b=P.read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest();assert sha(b)=='1e1423ff8439778ffc352dfd0a40b4fc495974fdfdf2281ceb07837b992e5981'
phoff=struct.unpack_from('<Q',b,32)[0];psz,pnum=struct.unpack_from('<HH',b,54);ph=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*psz) for i in range(pnum)]
def raw(addr,n):
 p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+n<=p[3]+p[5]);return b[p[2]+addr-p[3]:p[2]+addr-p[3]+n]
block=raw(0xae700,0x34);cont=raw(0xae734,0x3c);subs=raw(0xae6fc,4);helper=raw(0x9e03228,44)
assert subs.hex()=='63060071';assert struct.unpack_from('<I',cont,4)[0]==0x7a140294
assert struct.unpack('<11I',helper)==(0xd53bd070,0xf940fe10,0x91400610,0x91392210,0xf9400210,0xb50000b0,0xd53bd070,0xf940fe10,0x91400210,0x91004210,0xd65f03c0)
(O/'original-range.bin').write_bytes(block);(O/'original-continuation.bin').write_bytes(cont);(O/'original-helper.bin').write_bytes(helper)
relocations=[]
def emit(data,base,omit_af=False):
 out=[]
 for i,(word,) in enumerate(struct.iter_unpack('<I',data)):
  if word>>26==0b100101:
   assert base+i*4 in (0xae720,0xae75c)
   out.append('bl context_fixture');relocations.append(dict(address=hex(base+i*4),original_word=hex(word),fixture='BL context_fixture',reason='Relocated call to copied helper with explicit TLS source substitutions'))
  else:out.append('.inst '+hex(0xd503201f if omit_af and base+i*4==0xae76c else word))
 return '\n'.join(out)+'\n'
asm=r'''
.text
.p2align 2
.global fixture
.type fixture,%function
fixture:
 stp x29,x30,[sp,#-80]!
 stp x19,x20,[sp,#16]
 stp x21,x22,[sp,#32]
 stp x23,x24,[sp,#48]
 stp x27,x28,[sp,#64]
 mov x29,sp
 mov x27,x4
 mov x23,x1
 mov x24,x2
 mov x22,x3
 adr x9,body_table
 ldr x11,[x9,x0,lsl #3]
 adr x21,done
 ldr x9,[x23,#64]
 sub sp,sp,x9
 ldp x4,x5,[x23]
 ldp x6,x16,[x23,#16]
 ldr x30,[x23,#32]
 ldr x9,[x23,#40]
 ldp x19,x20,[x23,#48]
 msr nzcv,x9
 br x11
.macro snapshot offset
 stp x3,x4,[x22,#\offset]
 stp x5,x6,[x22,#(\offset+16)]
 stp x16,x30,[x22,#(\offset+32)]
 mrs x9,nzcv
 mov x10,sp
 stp x9,x10,[x22,#(\offset+48)]
 ldrh w10,[x24,#156]
 stp x20,x10,[x22,#(\offset+64)]
.endm
'''
for name,skip,badcarry,badaf in [('original',False,False,False),('skipped',True,False,False),('badcarry',True,True,False),('badaf',True,False,True)]:
 asm+=name+':\n.inst '+hex(struct.unpack('<I',subs)[0])+'\nsnapshot 0\n'
 if skip:asm+='b .Lafter_'+name+'\n'+emit(block[4:],0xae704)+'.Lafter_'+name+':\n'
 else:asm+=emit(block,0xae700)
 asm+='snapshot 80\n'
 if badcarry:asm+='cmp wzr,wzr\n'
 asm+=emit(cont,0xae734,omit_af=badaf)+'snapshot 160\nb done\n'
asm+='parity:\nmov x3,x19\nsnapshot 0\n'+emit(block,0xae700)+'snapshot 80\nsnapshot 160\nb done\n'
asm+='context_fixture:\n'
for word, in struct.iter_unpack('<I',helper):asm+='.inst '+hex(0xaa1b03f0 if word==0xd53bd070 else word)+'\n'
asm+=r'''
done:
 mov sp,x29
 ldp x19,x20,[sp,#16]
 ldp x21,x22,[sp,#32]
 ldp x23,x24,[sp,#48]
 ldp x27,x28,[sp,#64]
 ldp x29,x30,[sp],#80
 ret
.p2align 3
body_table:
.quad original,skipped,parity,badcarry,badaf
.section .note.GNU-stack,"",%progbits
'''
(W/'fixture.S').write_text(asm);shutil.copy2(W/'fixture.S',O/'fixture.S')
source=Path(__file__).with_name('bank.c');shutil.copy2(source,O/'bank.c')
cmd=['/usr/bin/aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-Wall','-Wextra',str(source),str(W/'fixture.S'),'-lm','-o',str(W/'bank')]
p=subprocess.run(cmd,text=True,capture_output=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
# Inspect the actual compiled fixture words, not only generated assembly text.
bank_bytes=(W/'bank').read_bytes();symbols=subprocess.check_output(['/usr/bin/aarch64-linux-gnu-nm','-n',str(W/'bank')],text=True)
addresses={l.split()[-1]:int(l.split()[0],16) for l in symbols.splitlines() if len(l.split())==3 and l.split()[-1] in ('original','skipped')}
po=struct.unpack_from('<Q',bank_bytes,32)[0];pz,pn=struct.unpack_from('<HH',bank_bytes,54);ps=[struct.unpack_from('<IIQQQQQQ',bank_bytes,po+i*pz) for i in range(pn)]
def bank_word(a):
 p=next(p for p in ps if p[0]==1 and p[3]<=a and a+4<=p[3]+p[5]);return struct.unpack_from('<I',bank_bytes,p[2]+a-p[3])[0]
assert bank_word(addresses['skipped']+36)==0x1400000d
for n in ('original','skipped'):
 assert bank_word(addresses[n])==0x71000663 and bank_word(addresses[n]+124)==0x7a140294
p=subprocess.run(['/usr/bin/qemu-aarch64-static',str(W/'bank')],text=True,capture_output=True);(O/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
shutil.copy2(W/'bank',O/'equivalence-bank');result=json.loads(p.stdout)
r=dict(task='T2070',status='PASS_ISOLATED_RANGE_EQUIVALENCE',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_elf_sha256=sha(b),function='_fn_0x1520',range=['0xae700','0xae734'],continuation_end='0xae770',range_sha256=sha(block),continuation_sha256=sha(cont),helper_sha256=sha(helper),preserved_words={'0xae6fc':subs.hex(),'0xae738':cont[4:8].hex()},isolated_branch=dict(address='0xae700',target='0xae734',original_word=block[:4].hex(),replacement_word=struct.pack('<I',0x1400000d).hex()),call_relocations=relocations,helper_fixture=dict(original_address='0x9e03228',words=11,unchanged_words=9,substitutions=[dict(word='MRS x16,TPIDRRO_EL0',replacement='MOV x16,x27',offset=o) for o in [0,24]],purpose='Supply isolated ThreadVars pointer; actual following loads/adds/CBNZ/RET copied unchanged; both active-context and fallback paths tested'),compiled_fixture_words=dict(branch='0x1400000d',SUBS='0x71000663',SBCS='0x7a140294',verified=True),results=result,command=cmd,toolchain=subprocess.check_output([cmd[0],'--version'],text=True).splitlines()[0],qemu=subprocess.check_output(['/usr/bin/qemu-aarch64-static','--version'],text=True).splitlines()[0],candidate_created=False,selection_authorized=False,ready=False,FTP=False,limits=['Isolated instruction/continuation equivalence; not dominance or exclusion proof and not site selection authorization.','Call displacements relocated for fixture; two TPIDRRO reads in copied helper replaced with supplied ThreadVars pointer. Not Horizon TLS execution.','Observer checks cover architectural JP/JNP/SETP/CMOVP/LAHF/SAHF/PUSHF truth functions, not execution of translated guest reader functions.','No NRO, check_nro, ISA or THOR-2 verdict. No corpus regeneration or global helper modification.'])
assert sha(P.read_bytes())==r['base_elf_sha256']
r['evidence_sha256']={p.name:sha(p.read_bytes()) for p in O.iterdir() if p.is_file() and p.name!='verification.json'}
(O/'verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(status=r['status'],results=result,ready=False)))
