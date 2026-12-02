"""Bind every retained executable section of ON dispatcher to final instructions."""
from pathlib import Path
import json,struct,re,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I04-memcmp';E=O/'isa-evidence-t1831'
def rd(p):return json.loads(Path(p).read_text())
def put(n,x):(E/n).write_text(json.dumps(x,indent=2))
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
v=rd(O/'verification.json');b,secs,syms,ph=read(R/v['artifacts']['elf_final']['path']);obj=R/'out/night-20261201/fast-memcmp-active/ON/lift_dispatch.o';ob,os,osy,_=read(obj)
m=(R/v['artifacts']['map']['path']).read_text();allocated=m.split('Linker script and memory map',1)[1];maps={}
for mat in re.finditer(r'^ (\.[\w.]+)\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+) lift_dispatch\.o$',allocated,re.M):maps[mat[1]]=(int(mat[2],16),int(mat[3],16))
def at(a,n):
 for s in secs.values():
  if s[1]!=8 and s[3]<=a and a+n<=s[3]+s[5]:return b[s[4]+a-s[3]:s[4]+a-s[3]+n]
 raise ValueError(hex(a))
def signed(x,bits):return x-(1<<bits) if x&(1<<(bits-1)) else x
rows=[];discarded=[];total=0
h=struct.unpack_from('<16sHHIQQQIHHHHHH',ob);ss=[struct.unpack_from('<IIQQQQIIQQ',ob,h[6]+i*h[11]) for i in range(h[12])];relocs=rd(E/'object-binding.json')['relocations']
for name,s in os.items():
 if not s[2]&4 or not s[5]:continue
 if name not in maps:
  assert name=='.text.me1_diag_block' and re.search(r'\.text.me1_diag_block\s+0x0+\s+0x1c lift_dispatch.o',m.split('Linker script and memory map')[0]);discarded.append(name);continue
 base,size=maps[name];assert size==s[5];raw=ob[s[4]:s[4]+s[5]];linked=at(base,size);patched=bytearray(raw);rr=[]
 for r in [x for x in relocs if x['section']==name]:
  pos=r['offset'];kind=r['type'];sn=r['symbol'];idx=r['symbol_section'];add=r['addend'];w=struct.unpack_from('<I',linked,pos)[0];ow=struct.unpack_from('<I',raw,pos)[0];pc=base+pos;section=next((k for k,z in os.items() if idx<len(ss) and z==ss[idx]),None)
  if sn and sn in syms:
   wrapped='__wrap_'+sn
   flags=rd(O/'link-command.json')['command'];effective=wrapped if any(('--wrap='+sn) in f or ('--wrap,'+sn) in f for f in flags) else sn
   target=syms[effective][3]+add
  elif section in maps and section!='.rodata.str1.8':target=maps[section][0]+r['symbol_value']+add
  else:target=None
  if kind in (275,311):assert (w&~0x60ffffe0)==(ow&~0x60ffffe0)
  if kind==277:assert (w&~0x003ffc00)==(ow&~0x003ffc00)
  if kind==312:assert (w&0x3ff)==(ow&0x3ff)
  if kind in (549,551):
   assert section=='.tbss' or sn in syms
   if not sn:target=maps['.tbss'][0]-next(p[3] for p in ph if p[0]==7)+r['symbol_value']+add
   target+=16
   expect=(ow&~0x003ffc00)|(((target>>12) if kind==549 else target&4095)<<10);assert w==expect,(name,pos,kind,sn,hex(target),hex(w),hex(expect))
  elif kind in (282,283):
   delta=target-pc;assert delta%4==0 and -(1<<27)<=delta<(1<<27);assert w==(ow&~0x03ffffff)|((delta>>2)&0x03ffffff),(name,pos,sn,hex(target),hex(pc+signed(w&0x3ffffff,26)*4))
  elif kind in (275,311):
   assert w&0x9f000000==0x90000000
   actual=(pc&~4095)+(signed(((w>>29)&3)|(((w>>5)&0x7ffff)<<2),21)<<12)
   if kind==311:
    nw=struct.unpack_from('<I',linked,pos+4)[0]
    if nw&0xffc00000==0x91000000:actual+=(nw>>10)&4095
    else:
     assert nw&0xffc00000==0xf9400000;actual=struct.unpack('<Q',at(actual+(((nw>>10)&4095)*8),8))[0]
    assert actual==target,(name,pos,sn,hex(actual),hex(target))
   elif target is not None:assert actual==target&~4095,(sn,section,hex(actual),hex(target))
   else:assert section=='.rodata.str1.8'
  elif kind in (277,312):
   if kind==312:
    assert w&0xffc00000 in (0x91000000,0xf9400000)
    if w&0xffc00000==0xf9400000:
     struct.pack_into('<I',patched,pos,w);rr.append(dict(offset=pos,type=kind,symbol=sn,target=hex(target),GOT_pointer_checked_with_ADRP=True));continue
   if target is not None:assert ((w>>10)&4095)==target&4095
   else:
    assert section=='.rodata.str1.8';pair=max(x['offset'] for x in relocs if x['section']==name and x['type']==275 and x['symbol_section']==idx and x['addend']==add and x['symbol_value']==r['symbol_value'] and x['offset']<pos);pw=struct.unpack_from('<I',linked,pair)[0];assert (pw&31)==((w>>5)&31);actual=((base+pair)&~4095)+(signed(((pw>>29)&3)|(((pw>>5)&0x7ffff)<<2),21)<<12)+((w>>10)&4095)
    z=os[section];start=z[4]+r['symbol_value']+add;end=ob.index(0,start)+1;assert at(actual,end-start)==ob[start:end];target=actual
  else:raise AssertionError(kind)
  struct.pack_into('<I',patched,pos,w);rr.append(dict(offset=pos,type=kind,symbol=sn,section=section,target=hex(target) if target is not None else 'page checked with following low12 relocation'))
 assert patched==linked,(name,'nonrelocation bytes differ');total+=len(rr);rows.append(dict(section=name,address=hex(base),bytes=size,relocations=rr))
assert total==403,(total,discarded)
put('linked-active-dispatch.json',dict(status='PASS',object_sha256=hashlib.sha256(ob).hexdigest(),retained_sections=rows,discarded_executable_sections=discarded,relocations_checked=total,nonrelocation_bytes_exact=True,scope='All retained executable sections; merged strings verified by bytes; GOT entries dereferenced or relaxed to direct ADRP+ADD; data/eh_frame not byte-replayed'))
print('ACTIVE_DISPATCH_BINDING_PASS',total)
