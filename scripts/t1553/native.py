from pathlib import Path
import struct,json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];B=R/'out/t1553';O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');BASE=Path('/home/icasula/e2-t1516-compose127/runtime/switch/build-127-jumptable-corpus-ME1')
def extract(path,array,stride,field):
 b=path.read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];symidx=next(i for i,s in enumerate(ss) if s[1]==2);s=ss[symidx];st=ss[s[6]];strings=b[st[4]:st[4]+st[5]];syms=[]
 for i in range(s[4],s[4]+s[5],s[9]):
  no,info,other,sec,value,size=struct.unpack_from('<IBBHQQ',b,i);name=strings[no:strings.index(0,no)].decode() if no else '';syms.append((name,info,sec,value,size))
 a=next(x for x in syms if x[0]==array);_,_,sec,start,size=a;assert size%stride==0
 reloc={}
 for s in ss:
  if s[1]==4 and s[7]==sec:
   assert s[6]==symidx
   for pos in range(s[4],s[4]+s[5],s[9]):
    at,info,addend=struct.unpack_from('<QQq',b,pos);reloc[at]=(info>>32,info&0xffffffff,addend)
 rows=[]
 for at in range(start+field,start+size,stride):
  if at not in reloc:
   assert struct.unpack_from('<Q',b,ss[sec][4]+at)[0]==0;continue
  sym,typ,addend=reloc[at];assert typ==257,(path,typ)
  name,info,targetsec,value,_=syms[sym];assert name and info>>4 in [1,2],(path,name,info)
  assert not targetsec or ss[targetsec][2]&4,(path,name,'not executable')
  rows.append(dict(symbol=name,addend=addend,array=array,slot=(at-start-field)//stride))
 return dict(path=str(path),sha256=hashlib.sha256(b).hexdigest(),slots=size//stride,rows=rows)
providers=[extract(BASE/'imports_gen.o','import_slots',32,16),extract(BASE/'shims_gen.o','shim_table',16,8)]
refs=json.loads((O.parent/'127-jumptable-corpus-prepared/receipt.json').read_text())['runtime']
for p in providers:assert refs[Path(p['path']).name]==p['sha256']
rows=[r for p in providers for r in p['rows']];src=['.section lift_bounded_v2_native.production,"a",%progbits\n.balign 8\n']
for r in rows:src +=['.quad 0x32564954414e\n',f'.quad {r["symbol"]} + ({r["addend"]}) - .\n']
(B/'native_v2.S').write_text(''.join(src));subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c',str(B/'native_v2.S'),'-o',str(B/'bounded_native_v2.o')],check=True)
(O/'native-binding.json').write_text(json.dumps(dict(metadata_format=2,providers=providers,count=len(rows)),indent=2));print('relative native whitelist',len(rows),'identities')
