from pathlib import Path
import subprocess,struct,json,hashlib,re
O=Path('/mnt/v/masseffect/me1-sw2/out/132b-cpu-memory-selfcheck-prepared');T='132b-cpu-memory-selfcheck';V=O.parents[1];elf=O/(T+'-nx2.elf')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((O/'verification.json').read_text());assert sha(elf)==v['ELF']['sha256']
b=elf.read_bytes();phoff=struct.unpack_from('<Q',b,32)[0];phsize,phcount=struct.unpack_from('<HH',b,54)
def at(addr,n):
 for i in range(phcount):
  kind,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,phoff+i*phsize)
  if kind==1 and va<=addr and addr+n<=va+fs:return b[off+addr-va:off+addr-va+n]
 raise ValueError(hex(addr))
assert at(0x5044a0,6)==b'START\0'
for name,start,end in [('main',0x9afc0,0x9b338),('present',0xa5a40,0xa6100),('console',0x9c200,0x9c3a0)]:
 data=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dC',f'--start-address={start}',f'--stop-address={end}',str(elf)],text=True)
 (O/(name+'-reachability.asm')).write_text(data)
(O/'symbols.txt').write_text(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(elf)],text=True))
main=(O/'main-reachability.asm').read_text();present=(O/'present-reachability.asm').read_text()
assert '9b03c:' in main and 'add\tx0, x0, #0x4a0' in main
for sink in ['<open>','<write>','<fsync>','<Selfcheck132::Run(', '<Selfcheck132::Present(']:assert sink in main,sink
for sink in ['<consoleInit>','<printf>','<consoleUpdate>','<padUpdate>','<consoleExit>','<svcOutputDebugString>']:assert sink in present,sink
assert present.index('<printf>')<present.index('<consoleUpdate>')<present.index('<padUpdate>')
assert 'ubfx\tw0, w2, #10, #1' in present and 'tbz\tw21, #0' in present
assert 'tbnz\tw0, #0' in present # consoleInitialised check is generated before pad init.
# Directly compare every versioned source blob; scope is local delta, never global provenance.
for row in v['sources']:
 blob=subprocess.check_output(['git','-C',str(V),'show',v['object_source_commit']+':'+row['path']]);assert hashlib.sha256(blob).hexdigest()==row['sha256']
archives={}
for line in (O/(T+'.map')).read_text().splitlines():
 if line.startswith('LOAD '):
  p=Path(line[5:].strip())
  if p.suffix=='.a' and p.is_file():archives[str(p.resolve())]=sha(p)
assert archives=={str(Path(k).resolve()):h for k,h in v['inherited_archives']['files'].items()},'effective archive delta'
notes=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-n',str(elf)],text=True);(O/'elf-notes.txt').write_text(notes)
v['build_id_elf']=re.search(r'Build ID: (\w+)',notes)[1]
v['reachability']={'status':'STATIC_LINKED_PATHS_VERIFIED_NOT_PHYSICAL','evidence':['main-reachability.asm','present-reachability.asm','console-reachability.asm','symbols.txt'],'START':{'literal_address':'0x5044a0','main_open':'0x9b00c','main_write':'0x9b0a8','main_fsync':'0x9b300','run_after_start':'0x9b118'},'display':{'main_to_present':'0x9b180','console_init':'0xa5aec','printf':'0xa5cf4','first_update':'0xa5d50','pad_update':'0xa5dd8','plus_bit':10,'neutral_state_gate':'w21 bit 0 checked before accepting plus','consoleInitialised':'non-null and bit field tested before pad init'},'limit':'Static linked paths plus functional host tests; not a claim that the console screen or SD worked physically.'}
v['new_source_blob_identity']='MATCH_FOR_LOCAL_VERSIONED_SOURCES_ONLY'
v['effective_archives_map_verified_by_hash']=True
v['check_nro_script']={'source_commit':v['producer']['integration_commit'],'sha256':sha('/mnt/v/masseffect/build/t1659-probe-selfcheck/check_nro.py'),'scope':'format and binary checks; not global source provenance'}
v['configs']={'off':{'bytes':2,'hex':'300a','sha256':sha(O/'configs/off/me1-cpu-memory-probe.cfg')}}
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
print('PASS linked START/write/fsync, result presentation before pad and neutral/new-plus gate; no physical claim')
