from pathlib import Path
import struct,json,re,subprocess,hashlib
R=Path(__file__).resolve().parents[1]; O=R/'out/t1195';O.mkdir(parents=True,exist_ok=True)
P=Path('/mnt/v/masseffect/me1-sw2/out/t1190-compose'); B=Path('/home/icasula/e2-t1008-nro84'); E=P/'103-cpp-function-ME1.elf';BE=B/'runtime/switch/build-84-object-wakes-ME1/84-object-wakes-ME1-nx2.elf'
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Elf:
 def __init__(self,p):
  self.p=Path(p);self.b=self.p.read_bytes();b=self.b;off=struct.unpack_from('<Q',b,40)[0];sz,n,si=struct.unpack_from('<HHH',b,58);self.ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=self.ss[si];strings=b[st[4]:st[4]+st[5]];self.names=[strings[x[0]:].split(b'\0',1)[0].decode() for x in self.ss];self.sy={};self.symbols=[]
  for sec in self.ss:
   if sec[1]!=2:continue
   st=self.ss[sec[6]];strings=b[st[4]:st[4]+st[5]]
   for off in range(sec[4],sec[4]+sec[5],24):
    no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off);name=strings[no:strings.find(b'\0',no)].decode();self.symbols.append((name,idx,val,size));self.sy[name]=val
 def at(self,a,n):
  for x in self.ss:
   if x[1]!=8 and x[3]<=a and a+n<=x[3]+x[5]:return self.b[x[4]+a-x[3]:x[4]+a-x[3]+n]
  raise ValueError((hex(a),n))
 def word(self,a):return struct.unpack('<I',self.at(a,4))[0]
def sx(v,n):return v-(1<<n) if v>>(n-1) else v
def branch(e,a):return a+(sx(e.word(a)&0x3ffffff,26)<<2)
def adrp(e,a):
 w=e.word(a);return (a&~4095)+(sx(((w>>5)&0x7ffff)*4+((w>>29)&3),21)<<12)
e=Elf(E);base=Elf(BE);s=e.sy;entry=s['_fn_0x604110'];ad=s['lift_cpp_decode_guest_entry'];core=s['lift_cpp_decode_604110'];orig=s['L_decode_original']
assert e.word(entry)==0xa9bf7bf1
selector=adrp(e,entry+4)+((e.word(entry+8)>>10)&4095)*4
assert selector==s['lift_cpp_decode_enabled'];assert entry+12+(sx((e.word(entry+12)>>5)&0x7ffff,19)<<2)==orig
assert branch(e,entry+20)==ad
assert e.word(orig)==0xa8c17bf1 and e.word(orig+4)==0xf81f0ffe
assert branch(e,ad+140)==s['_recomp_guest_context_v2'] and branch(e,ad+156)==core
# Compare original function including return, excluding only corpus gate.
end=s['_fn_0x6042a0'];old=base.sy['_fn_0x604110'];oldend=base.sy['_fn_0x6042a0'];assert end-(orig+4)==oldend-old
# Calls to context move with linking; normalize only BL immediates and verify targets.
x=e.at(orig+4,end-orig-4);y=base.at(old,oldend-old);calls=[]
xx=bytearray(x);yy=bytearray(y)
for i in range(0,len(x),4):
 wx,wy=struct.unpack_from('<I',x,i)[0],struct.unpack_from('<I',y,i)[0]
 if wx>>26==wy>>26==0x25:
  assert branch(e,orig+4+i)==s['_recomp_guest_context_v2'];assert branch(base,old+i)==base.sy['_recomp_guest_context_v2'];xx[i:i+4]=yy[i:i+4]=bytes(4);calls.append(i)
assert xx==yy
# Bind the guest-address lookup tuple to the decoded native gate, and verify
# an actual in-corpus direct caller resolves to that same entry.
pair=struct.pack('<QQ',0x604110,entry);matches=[]
for sec in e.ss:
 if not sec[2]&2 or sec[1]==8:continue
 data=e.b[sec[4]:sec[4]+sec[5]];off=data.find(pair)
 if off>=0:matches.append(sec[3]+off)
assert len(matches)==1
caller=s['_fn_0x603210'];caller_end=s['_fn_0x603d30'];callers=[a for a in range(caller,caller_end,4) if e.word(a)>>26==0x25 and branch(e,a)==entry];assert callers
trace=dict(status='PASS',elf_sha256=h(E),entry_guest='0x604110',entry_native=hex(entry),guest_lookup_pair_native=hex(matches[0]),guest_lookup_pair_bytes=pair.hex(),direct_guest_caller='0x603210',direct_caller_BL=[hex(a) for a in callers],selector_native=hex(selector),on_adapter=hex(ad),on_core=hex(core),off_restore=hex(orig),original_body=hex(orig+4),original_bytes=len(x),original_normalized_sha256=hashlib.sha256(xx).hexdigest(),context_calls_normalized=calls,entry_words=[hex(e.word(entry+i)) for i in range(0,44,4)])
t='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
for name,a,n in [('entry',entry,100),('adapter',ad,340),('core',core,2960),('boot',s['lift_cpp_decode_boot'],300)]:
 if not (O/(name+'-final.disasm')).exists():(O/(name+'-final.disasm')).write_text(subprocess.check_output([t+'objdump','-d','--start-address='+hex(a),'--stop-address='+hex(a+n),str(E)],text=True))
# Match exact object provenance against sealed 84 receipt and final map ranges.
obj=Path('/mnt/v/masseffect/me1-sw2/out/t1008/sw_libc_shims.o');candidate=Path('/home/icasula/e2-t1190-nro103/runtime/switch/build-103-cpp-function-ME1/sw_libc_shims.o');receipt=json.loads((P/'reference84-evidence/delivery.json').read_text());assert h(obj)==h(candidate)==receipt['object']['sha256'];assert h(BE)==receipt['elf']['sha256'];ob=Elf(obj)
def ranges(p):
 text=Path(p).read_text();ans={}
 for m in re.finditer(r'^ (\.[^\s]+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+) sw_libc_shims\.o$',text,re.M):
  name,a,n=m.groups()
  if int(a,16):ans[name]=(int(a,16),int(n,16))
 return ans
bm=ranges(B/'runtime/switch/build-84-object-wakes-ME1/84-object-wakes-ME1.map');cm=ranges(P/'103-cpp-function-ME1.map');assert bm.keys()==cm.keys()
rels={};types=set()
for sec in ob.ss:
 if sec[1]!=4:continue
 name=ob.names[sec[7]];rows=[]
 for off in range(sec[4],sec[4]+sec[5],24):
  a,info,add=struct.unpack_from('<QQq',ob.b,off);rows.append((a,info&0xffffffff));types.add(info&0xffffffff)
 rels[name]=rows
rows=[];changed=[]
for name,(a,n) in cm.items():
 idx=ob.names.index(name);sec=ob.ss[idx]
 if not sec[2]&4:continue
 ba,bn=bm[name];assert bn==n==sec[5];x=e.at(a,n);y=base.at(ba,n);z=ob.b[sec[4]:sec[4]+n];xx=bytearray(x);yy=bytearray(y);zz=bytearray(z);relocs=[]
 for off,typ in rels.get(name,[]):
  # Preserve instruction opcode/register bits; mask only relocated immediate bits.
  mask={541:0x60ffffe0,542:0x003ffc00,311:0x60ffffe0,312:0x003ffc00,275:0x60ffffe0,277:0x003ffc00,278:0x003ffc00,284:0x003ffc00,285:0x003ffc00,286:0x003ffc00,299:0x003ffc00,282:0x03ffffff,283:0x03ffffff,273:0x00ffffe0,274:0x60ffffe0,261:0xffffffff}.get(typ)
  assert mask is not None,(name,typ)
  vals=[struct.unpack_from('<I',v,off)[0] for v in [x,y,z]]
  if typ in [541,542]:
   assert vals[0]==vals[1], 'TLS offset or instruction changed'
   assert vals[0]&0xffe00000==(0xd2a00000 if typ==541 else 0xf2800000)
   # Linker TLSIE -> local-exec MOVZ/MOVK relaxation, identical in both ELF.
   zz[off:off+4]=x[off:off+4]

  for v in [xx,yy,zz]:struct.pack_into('<I',v,off,struct.unpack_from('<I',v,off)[0]&~mask)
  relocs.append(dict(offset=off,type=typ,final103=hex(vals[0]),final84=hex(vals[1]),input=hex(vals[2])))
 assert xx==yy==zz,name
 rows.append(dict(section=name,native103=hex(a),native84=hex(ba),bytes=n,raw_identical=x==y,normalized_sha256=hashlib.sha256(xx).hexdigest(),relocations=relocs))
 if x!=y:changed.append(name)
# Identical input object means identical debug sections too; final ELF debug may move
# due to runtime_lift recompilation and link layout, but is not loaded/executable.
final_debug=[dict(section=n,bytes103=v[5],bytes84=base.ss[base.names.index(n)][5],equal=e.b[v[4]:v[4]+v[5]]==base.b[base.ss[base.names.index(n)][4]:base.ss[base.names.index(n)][4]+base.ss[base.names.index(n)][5]],allocated=bool(v[2]&2)) for n,v in zip(e.names,e.ss) if n.startswith('.debug') and n in base.names];assert all(not x['allocated'] for x in final_debug)
nonalloc=[dict(section=n,bytes=v[5]) for n,v in zip(ob.names,ob.ss) if n.startswith('.debug')];assert all(not ob.ss[ob.names.index(x['section'])][2]&2 for x in nonalloc)
shims=dict(status='PASS',input_sha256=h(obj),candidate_object_identical=True,exact84_elf_sha256=h(BE),producer_object=receipt['object'],linked_executable_sections=rows,changed_raw_sections_only_relocation_immediates=changed,debug_sections_identical_in_input_objects=nonalloc,final_elf_debug=final_debug,explanation='The sealed T1008 object and candidate input are byte-identical, including debug. Every linked executable section matches the original input and exact84 after masking only declared relocation immediate bits, retaining opcode/register bits. Raw final differences are link-address relocation, not source or executable policy changes. TLSIE ADRP/LDR pairs are relaxed by ld into MOVZ/MOVK with identical complete instruction bytes and TLS offsets in exact84 and103. Final ELF debug addresses/layout can differ and are not SHF_ALLOC.')
(O/'entry-trace.json').write_text(json.dumps(trace,indent=2));(O/'shims.json').write_text(json.dumps(shims,indent=2));print('PASS final entry trace; shims',len(rows),'executable sections',sum(x['bytes'] for x in rows),'bytes; relocation types',sorted(types))
