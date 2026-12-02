from pathlib import Path
import json,struct,hashlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache';E=O/'final-gate-evidence-t1846';ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);v=json.loads((O/'verification.json').read_text());b,s,y,ph=ns['read'](R/v['artifacts']['elf_final']['path'])
def at(a,n):
 for z in s.values():
  if z[1]!=8 and z[3]<=a and a+n<=z[3]+z[5]:return b[z[4]+a-z[3]:z[4]+a-z[3]+n]
 raise ValueError(hex(a))
m=struct.unpack('<I',at(4,4))[0];raw=at(m,64);assert raw[:4]==b'MOD0';bs,be=struct.unpack_from('<ii',raw,8);bs+=m;be+=m;p=y['recomp_indirect_packed_cache'][3];assert bs<=p and p+32768<=be
nl=raw[0x1c:0x20];nl1=raw[0x28:0x2c];relro=None
if nl==b'LNY0' and nl1==b'LNY1':
 a,z=struct.unpack_from('<ii',raw,0x2c);a+=m;z+=m;assert z<=p or a>=p+32768;relro=dict(interval=[hex(a),hex(z)],disjoint_payload=True,permission=1,attribute_mask=16,attribute_value=16)
slots=[]
for name,z in s.items():
 if z[1]==19:
  cursor=0
  for val, in struct.iter_unpack('<Q',b[z[4]:z[4]+z[5]]):
   if val&1:
    for i in range(63):
     if val&(1<<(i+1)):slots.append(cursor+8*i)
    cursor+=63*8
   else:slots.append(val);cursor=val+8
assert not any(p<=a<p+32768 for a in slots)
q=dict(status='PASS_IDENTIFIED_STARTUP_RESET_AND_RELRO_INTERVAL_ONLY',MOD0=hex(m),BSS_zero_interval=[hex(bs),hex(be)],payload_interval=[hex(p),hex(p+32768)],payload_covered_by_startup_memset=True,reset_site='__nx_dynamic+0x44 at0xac9d924: memset(BSS_start,0,BSS_end-BSS_start), before init/main',RELRO=relro,RELR_slots=len(slots),RELR_payload_writes=0,ordering=['_start+0xa8 __nx_dynamic: BSS memset and relocation then RELRO permission/attribute','_start+0xc0 __libnx_init','__libnx_init tail __libc_init_array','_start+0xdc main','main+0x648 first threadStart at0xa27c8'],unresolved_mapping_intervals=['threadCreate svcMapMemory/UnmapMemory stack addresses depend on runtime allocations','nvkmd_nvgpu_native_backing_restore_abandoned and backing_release call svcSetMemoryAttribute on backing allocations; pointer-range disjointness with payload not yet traced','shmemMap svcMapSharedMemory dynamic chosen virtual address; not a named reference to payload'],platform_assumption='hbloader/Horizon map ordinary NRO BSS as CPU Normal coherent memory; absent exact installed loader identity/runtime mapping readback, not physical certification')
(E/'loader-intervals.json').write_text(json.dumps(q,indent=2));d=json.loads((O/'final-gate-evidence.json').read_text());d['memory']['loader_interval_evidence']=q;d['blocks'][1]='BSS zero and RELRO interval now resolved: startup memset covers payload; RELRO and RELR do not touch it. Remaining dynamic stack/shared/driver-backing mapping intervals and installed-loader Normal coherent contract are not yet bound to exact runtime ranges.';d['startup']['known_init_array_indirect']='__libc_init_array indirect iteration accounted by all132 explicit roots; other indirects remain open';d['utc']=str(datetime.datetime.now(datetime.timezone.utc));d['evidence']={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in E.iterdir() if f.is_file()};(O/'final-gate-evidence.json').write_text(json.dumps(d,indent=2));print(json.dumps(q))
