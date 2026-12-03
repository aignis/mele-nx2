"""Check resolved dispatch TLS pair in an exact linked ELF; no global ISA approval."""
from pathlib import Path
import struct,json,hashlib,argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--elf',required=True,type=Path);p.add_argument('--map',required=True,type=Path);p.add_argument('--harness',action='store_true');p.add_argument('--helper-archive',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
R=Path('/mnt/v/masseffect/me1-sw2');recipe=json.loads((R/'out/t2431-dispatch/recipe.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=a.elf.read_bytes();assert b[:7]==b'\x7fELF\x02\x01\x01';assert struct.unpack_from('<H',b,18)[0]==183
phoff=struct.unpack_from('<Q',b,32)[0];shoff=struct.unpack_from('<Q',b,40)[0];phe,phn,she,shn,shstr=struct.unpack_from('<HHHHH',b,54)
ph=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*phe) for i in range(phn)]
ss=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*she) for i in range(shn)];names=b[ss[shstr][4]:ss[shstr][4]+ss[shstr][5]]
def string(t,i):return t[i:t.index(0,i)].decode()
syms={}
for s in ss:
 if s[1]!=2:continue
 st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
 for i in range(s[4],s[4]+s[5],24):
  n,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,i);name=string(strings,n)
  if name:syms[name]=dict(info=info,index=idx,value=val,size=size)
def raw(va,n):
 for typ,flags,pos,v,_,fs,ms,align in ph:
  if typ==1 and flags&1 and v<=va and va+n<=v+fs:return b[pos+va-v:pos+va-v+n]
 raise AssertionError('not wholly executable LOAD')
def word(va):return struct.unpack('<I',raw(va,4))[0]
lookup=syms['recomp_lookup_guest']['value'];tls=syms['recomp_lookup_calls'];tp=syms['__aarch64_read_tp']['value']
assert tls['info']&15==6 and tls['index'] not in [0,0xfff1] and tls['size']==8
assert ss[tls['index']][2]&0x400
alignment=max(s[8] for s in ss if s[2]&0x400);bias=(16+alignment-1)//alignment*alignment;expected=tls['value']+bias
hi,lo=word(lookup+0x1c),word(lookup+0x20)
assert hi&~(0xfff<<10)==0x91400000 and lo&~(0xfff<<10)==0x91000000,'unexpected ADD opcode/registers'
resolved=(((hi>>10)&0xfff)<<12)+((lo>>10)&0xfff);assert expected<1<<24 and resolved==expected,(resolved,expected)
call=word(lookup+0x18);assert call>>26==0b100101
imm=call&0x3ffffff;imm=imm-(1<<26) if imm&(1<<25) else imm;assert lookup+0x18+imm*4==tp,'Direct helper BL required; independently audit any veneer'
assert raw(tp,12)==struct.pack('<III',0xd53bd060,0xf940fc00,0xd65f03c0),'actual libnx soft TP helper bytes differ'
mp=a.map.read_text();obj=R/'out/t2354-f41/dispatch/switch-dispatch_gen.o';assert sha(obj)==recipe['dispatch_sha256'];assert str(obj) in mp
lib=Path('/opt/devkitpro/libnx/lib/libnx.a');assert sha(lib)==recipe['libnx_sha256']
helper_archive=a.helper_archive or lib
assert ('/tmp/me1-build/t2431/readtp.o' if a.harness else str(helper_archive)+'(readtp.o)') in mp
member=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(helper_archive),'readtp.o'])
mo=struct.unpack_from('<Q',member,40)[0];me,mn,mi=struct.unpack_from('<HHH',member,58);sections=[struct.unpack_from('<IIQQQQIIQQ',member,mo+i*me) for i in range(mn)]
strings=member[sections[mi][4]:sections[mi][4]+sections[mi][5]]
texts=[member[s[4]:s[4]+s[5]] for s in sections if string(strings,s[0])=='.text.__aarch64_read_tp'];assert texts==[raw(tp,12)]
helper_provenance=dict(archive=str(helper_archive),archive_sha256=sha(helper_archive),member='readtp.o',member_sha256=hashlib.sha256(member).hexdigest(),executable_bytes_identical_to_libnx=True)
# No dynamic TLS relocation may remain for either code site.
for s in ss:
 if s[1]!=4:continue
 for i in range(s[4],s[4]+s[5],24):
  addr,info,addend=struct.unpack_from('<QQq',b,i)
  if addr in [lookup+0x1c,lookup+0x20]:assert not (ss[s[7]][2]&2 and string(names,s[0]) in ['.rela.dyn','.rela.plt'])
r=dict(task='T2431',status='PASS_ISOLATED_LINKER_COMPATIBILITY' if a.harness else 'PASS_DISPATCH_TLS_FINAL_RESOLUTION_ONLY',elf_sha256=sha(a.elf),map_sha256=sha(a.map),dispatch_sha256=sha(obj),lookup=hex(lookup),tls_symbol=tls,tls_alignment=alignment,tcb_bias=bias,expected_tprel=expected,resolved_tprel=resolved,instructions=[hex(hi),hex(lo)],helper=hex(tp),helper_provenance=helper_provenance,helper_bytes=raw(tp,12).hex(),global_approval=False,limits=['Only dispatch TLS pair and helper resolution','Map/member and exact bytes checked; no game execution or runtime TLS allocation proof','Remaining final ISA/NRO/provenance gates not replaced'])
a.output.write_text(json.dumps(r,indent=2)+'\n');print(r['status'], 'TPREL',resolved)
