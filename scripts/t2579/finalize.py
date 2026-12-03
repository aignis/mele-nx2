from pathlib import Path
import subprocess,json,hashlib,time,datetime,re,shutil
R=Path('/home/icasula/e3-ouncevk'); O=Path('/mnt/v/masseffect/me1-sw2/out/t2602');N=Path('/tmp/me1-build/t2602/build');P=Path('/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869');pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
lib=O/'driver/lib/libouncevk.a';ref=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared/driver/lib/libouncevk.a');assert sha(ref)=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
# Decode ELF sections directly: objdump on the monolithic object is quadratic here.
import struct

def elf_sections(path):
 data=path.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;elf=None
 while pos<len(data):
  size=int(data[pos+48:pos+58]);body=data[pos+60:pos+60+size]
  if body[:4]==b'\x7fELF':elf=body;break
  pos+=60+size+(size&1)
 assert elf is not None and elf[4:6]==b'\x02\x01'
 off=struct.unpack_from('<Q',elf,40)[0];ent,num,strings=struct.unpack_from('<HHH',elf,58)
 headers=[struct.unpack_from('<IIQQQQIIQQ',elf,off+i*ent) for i in range(num)]
 sh=headers[strings];names=elf[sh[4]:sh[4]+sh[5]];result={}
 for h in headers:
  name=names[h[0]:].split(b'\0',1)[0].decode();result[name]=(h,elf[h[4]:h[4]+h[5]])
 return result
sections=elf_sections(lib);functions={}
for name,op,opcode in [('native_mem_sync_to_gpu','cvac',0xd50b7a20),('native_mem_sync_from_gpu','civac',0xd50b7e20),('native_host_mem_sync_to_gpu','cvac',0xd50b7a20),('native_host_mem_sync_from_gpu','civac',0xd50b7e20)]:
 body=sections['.text.'+name][1];words=[x[0] for x in struct.iter_unpack('<I',body)]
 assert any(w&0xffffffe0==opcode for w in words),name
 assert 0xd5033f9f in words,name
 if op=='cvac':assert not any(w&0xffffffe0==0xd50b7e20 for w in words),name
 functions[name]={'cache_instruction':op,'opcode_without_Rt':hex(opcode),'barrier':'dsb sy','barrier_opcode':'0xd5033f9f','verified':True}
(O/'cache-instructions.json').write_text(json.dumps(functions,indent=2)+'\n')
def exports(path):
 sections=elf_sections(path);table=sections['.symtab'][1];strings=sections['.strtab'][1];names=[]
 for off in range(0,len(table),24):
  name,info,other,shndx,value,size=struct.unpack_from('<IBBHQQ',table,off)
  if info>>4 in [1,2] and shndx!=0:names.append(strings[name:].split(b'\0',1)[0].decode())
 return sorted(names)
assert exports(lib)==exports(ref),'export mismatch'
records=json.loads((O/'build.json').read_text());deps={};objs={}
for row in records['records']:
 if row.get('source'):
  src=Path(row['source']); src=src if src.is_absolute() else N/src
  if 'source_sha256' in row and src.is_file():assert sha(src)==row['source_sha256']
for row in records['records']:
 if row.get('object_sha256'):
  args=row['command'];objs[args[args.index('-o')+1]]=row['object_sha256'] if '-o' in args else None
for f in N.rglob('*.d'):
 try:entries=f.read_text().replace('\\\n',' ').split(': ',1)[1].split()
 except (UnicodeError,IndexError):continue
 for entry in entries:
  f2=Path(entry) if Path(entry).is_absolute() else N/entry
  if f2.is_file():deps[str(f2.resolve())]=sha(f2)
(O/'dependency-hashes.json').write_text(json.dumps(deps,indent=2)+'\n');(O/'object-hashes.json').write_text(json.dumps(objs,indent=2)+'\n')
recipe=Path('/home/icasula/e2-ouncevk-va-reserve-06d7dbd/scripts/package-vulkan.sh').read_text();(O/'package.sh').write_text(recipe.replace('VULKAN_BUILD="$SRC/build/native-headless"','VULKAN_BUILD="'+str(N)+'"'))
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();remote=subprocess.check_output(['git','-C',str(R),'ls-remote','origin','refs/heads/entrega/2579-v1-cvac'],text=True).split()[0];assert commit==remote
receipt={'task':'T2602','status':'LIBRARY_READY_PHYSICAL_ACCEPTANCE_PENDING','source_repository':'https://github.com/aignis/ouncevk.git','branch':'entrega/2579-v1-cvac','driver_commit':commit,'remote_verified':remote,'base':'a904c24b81fa569a1bae34ac0b7b49ebbf47b295','reference_sha256':sha(ref),'library':'out/t2602/driver/lib/libouncevk.a','library_sha256':sha(lib),'library_bytes':lib.stat().st_size,'functions':functions,'exports':'identical to reference','va_t1370':'all allocator/owner/VA sources unchanged; three V1 paths only','completed_four_compilations':'preserved in out/t2579; candidate objects reused, no rerun','build_seconds':records['seconds'],'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'recipe':'scripts/t2579/regenerate.py; source environment historical T1359 env.sh; out/t2602/package.sh','compiled_records':len(records['records']),'objects':len(objs),'temporary_loss':'/tmp/me1-build disappeared after packaging; object hashes preserved in build.json, library retained on V. No cleanup run by this task.','dependencies':len(deps),'provenance':'PARTIAL: primary tracked compilation sources match published blobs; generated headers, Rust dependency rlibs/proc macros and external inputs retained by hash. No full provenance PASS.','limits':'No QEMU, NRO, GPU or physical run in this task. E2 composes isolated F4; no F4-22-flip mix. Physical frame_ms/CP/submit/flush/bytes per frame and second load image/DeviceLost acceptance pending.'}
for target in [O/'receipt.json',P/'metadata/tasks/T2602/receipt.json']:target.write_text(json.dumps(receipt,indent=2)+'\n')
print('LIBRARY READY',sha(lib),lib.stat().st_size,'bytes; seconds',records['seconds'])
