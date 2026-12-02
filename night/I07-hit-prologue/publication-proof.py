from pathlib import Path
import struct,json,hashlib,datetime,shutil,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I07-hit-prologue';E=O/'preconstructor-t1851'
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
v=json.loads((O/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path'];b,s,y,ph=ns['read'](elf)
def at(a,n):
 for z in s.values():
  if z[1]!=8 and z[3]<=a and a+n<=z[3]+z[5]:return b[z[4]+a-z[3]:z[4]+a-z[3]+n]
 raise ValueError(hex(a))
slots=[]
for n,z in s.items():
 if z[1]==19:
  cursor=0
  for val, in struct.iter_unpack('<Q',b[z[4]:z[4]+z[5]]):
   if val&1:
    slots += [cursor+8*i for i in range(63) if val&(1<<(i+1))];cursor+=63*8
   else:slots.append(val);cursor=val+8
rows=json.loads((O/'row-relocations.json').read_text());rb=int(rows['table_address'],16);rs={rb+r[0] for r in rows['rows']};assert rs<=set(slots)
assert all(struct.unpack('<Q',at(rb+off,8))[0]==dest for off,name,add,dest in rows['rows'])
pp=R/'out/night-20261201/I02-quota-native/I02-quota-native-ME1-nx2.elf';bb,ss,yy,pph=ns['read'](pp)
comparisons={}
for n in ['recomp_lookup_guest','_recomp_guest_context_v2','__nx_dynamic','memset','__libnx_init']:
 a=y[n];pa=yy[n];z=s[next(k for k,w in s.items() if w[3]<=a[3]<w[3]+w[5] and w[1]!=8)];pz=ss[next(k for k,w in ss.items() if w[3]<=pa[3]<w[3]+w[5] and w[1]!=8)]
 x=at(a[3],a[4]);xx=bb[pz[4]+pa[3]-pz[3]:pz[4]+pa[3]-pz[3]+pa[4]]
 comparisons[n]={'I06_address':hex(a[3]),'I02_address':hex(pa[3]),'I06_size':a[4],'I02_size':pa[4],'bytes_equal':x==xx,'I06_sha256':hashlib.sha256(x).hexdigest(),'I02_sha256':hashlib.sha256(xx).hexdigest()}
z=s['.dynamic'];tags=dict(struct.iter_unpack('<QQ',b[z[4]:z[4]+z[5]]))
result={'ELF_sha256':hashlib.sha256(b).hexdigest(),'I02_ELF_sha256':hashlib.sha256(bb).hexdigest(),'RELR_slots':len(slots),'rows':len(rs),'all_row_pointer_slots_RELR':rs<=set(slots),'all_row_pointer_values_match_certified_destinations':True,'dynamic_tags':{hex(k):hex(val) for k,val in tags.items()},'comparisons':comparisons,'symbols':{n:y[n] for n in ['recomp_dispatch_rows','recomp_indirect_packed_cache','_start']}}
(E/'relocation-comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
