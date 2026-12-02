"""Bind rejected signal and read-only witnesses to the exact launched ELF."""
from pathlib import Path
import json,hashlib,struct,subprocess,gzip,zlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1957-thor-console-load'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'launch-manifest.json').read_text());run=json.loads((O/'startup-proof.json').read_text());inv=json.loads((O/'save-inventory.json').read_text())
bin=Path(m['binary']['path']);assert sha(bin)==m['binary']['sha256']==run['binary_sha256']
b=bin.read_bytes();phoff=struct.unpack_from('<Q',b,32)[0];ents,n=struct.unpack_from('<HH',b,54)
def read(va,size):
 for i in range(n):
  typ,flags,off,vaddr,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,phoff+i*ents)
  if typ==1 and vaddr<=va and va+size<=vaddr+fs:return b[off+va-vaddr:off+va-vaddr+size]
 return None
guards=[json.loads(x) for x in (O/'device/trap-guard.jsonl').read_text().splitlines()]
pc=int(guards[-1]['pc'],16) if guards else None
near=[]
if pc is not None:
 p=subprocess.Popen(['aarch64-linux-gnu-nm','-n',str(bin)],stdout=subprocess.PIPE,text=True)
 previous=[]
 for line in p.stdout:
  x=line.split()
  if len(x)!=3:continue
  try:a=int(x[0],16)
  except ValueError:continue
  if a<=pc:previous=(x[2],hex(a),hex(pc-a))
  elif previous:near=[previous,(x[2],hex(a),hex(a-pc))];break
 p.stdout.close();p.wait()
 dis=subprocess.run(['aarch64-linux-gnu-objdump','-d','--start-address='+hex(pc-32),'--stop-address='+hex(pc+40),str(bin)],capture_output=True,text=True,check=True).stdout
 (O/'rejected-pc.asm').write_text(dis)
static=read(pc,4) if pc is not None else None
code=bytes.fromhex(guards[-1]['code_hex']) if guards else b''
runtime=code[16:20] if len(code)>=20 else None
sites={int(x['host_pc'],16):x for x in m['application_probes']};sites[int(m['ret_probe']['host_pc'],16)]=m['ret_probe']
word=int.from_bytes(static,'little') if static else None
brk=word is not None and (word&0xffe0001f)==0xd4200000
result=dict(task='T1957',binary_sha256=sha(bin),source_commit=m['source_commit'],guard_records=guards,nearest_symbols=near,static_instruction_hex=static.hex() if static else None,runtime_instruction_hex=runtime.hex() if runtime else None,runtime_matches_elf=runtime==static if runtime else None,instrumented_site=sites.get(pc),static_is_brk=brk,brk_immediate=(word>>5)&65535 if brk else None,attribution='NOT_YET_CLASSIFIED',guard_preserved=True,run_returncode=run['returncode'],limits=['A rejected trap alone does not establish a game defect','Static instruction and nearest symbol identify code, not necessarily root cause'])
# Follow the exact mapped guest basic block, without changing its trap.
if near and near[0][0]=='L_fn_0x164a280_loc_0x164a292':
 guest_image=R/'out/lift/guest_image.bin'
 with guest_image.open('rb') as f:f.seek(0x164a280);guest_bytes=f.read(22)
 assert guest_bytes==bytes.fromhex('554889e589f7e8f5ab6a004885c074025dc30f0b0f0b')
 assert int(guards[-1]['registers'][19],16)==0 and runtime==static and brk
 result.update(attribution='PREEXISTING_TRANSLATED_GUEST_UD2_AFTER_NULL_ALLOCATION',guest_function='0x164a280',guest_trap_pc='0x164a292',guest_opcode='UD2',guest_rax='0x0',guest_malloc_import='0x1cf4e80',request_candidate_from_guest_rdi=guards[-1]['registers'][24],request_size_limit='RDI read at trap, not separately recorded at malloc entry',root_cause_of_null_allocation='NOT_PROVEN: exhaustion, fragmentation, corruption and HLE defects not distinguished',correction='NONE: do not skip UD2 or relax the guard')
 full=subprocess.run(['aarch64-linux-gnu-objdump','-d','--start-address='+hex(pc-0xc8),'--stop-address='+hex(pc+8),str(bin)],capture_output=True,text=True,check=True).stdout
 (O/'allocation-path.asm').write_text(full)
 with gzip.open(O/'device/startup.log.gz','rt',errors='replace') as f:
  errors=[line.rstrip() for line in f if 'Oodle_Core_Malloc_Failed' in line or 'oodlemalloc.cpp' in line]
 result['preceding_allocation_errors']=errors
(O/'trap-diagnosis.json').write_text(json.dumps(result,indent=2)+'\n')
events=run['application_witnesses'];patterns={'position_f32':struct.pack('<fff',-5195,10688.1045,-36077.84375),'rotation_i32':struct.pack('<iii',0,16384,0),'logical_map_ascii':b'MapNOR01','logical_map_utf16':'MapNOR01'.encode('utf-16le')}
hits=[]
for e in events:
 for label,window in e.items():
  if not isinstance(window,dict) or not window.get('readable') or 'hex' not in window:continue
  data=bytes.fromhex(window['hex'])
  for name,pattern in patterns.items():
   off=data.find(pattern)
   if off>=0:hits.append(dict(order=e['order'],guest_pc=e['guest_pc'],window=label,address=window['address'],pattern=name,offset=off))
checks=[]
for x in inv['files']:
 orig=Path(inv['original_root'].replace(chr(92),'/').replace('V:','/mnt/v'))/x['relative'];seed=O/'seed'/x['relative'];after=O/'device/savedata-after'/x['relative']
 checks.append(dict(relative=x['relative'],expected=x['sha256'],original=sha(orig),seed=sha(seed),after=sha(after)))
assert all(x['expected']==x['original']==x['seed']==x['after'] for x in checks)
options=[]
for e in events:
 if e['guest_pc']=='0xcb0428':
  for key,window in e.items():
   if key.startswith('url_option_') and isinstance(window,dict) and window.get('readable'):
    text=bytes.fromhex(window['hex']).decode('utf-16le',errors='replace').split('\0')[0]
    if text.startswith('LoadFromSave'):options.append(dict(order=e['order'],key=key,text=text))
ordered=[]
for e in events:
 src=bytes.fromhex(e['source_bytes']['hex']) if e['source_bytes']['readable'] else b''
 array=struct.unpack_from('<Qii',src,0x358) if len(src)>=0x368 else None
 ordered.append(dict(order=e['order'],guest_pc=e['guest_pc'],slot=e['slot'],source=e['source'],world=e['world'],neutral_count=e['neutral_count'],array_358=array))
result=dict(task='T1957',status='DIAGNOSTIC_ONLY_RESTORATION_NOT_ACREDITED',source_commit=m['source_commit'],binary=m['binary'],baseline='1bea154b1c07f9363e8104ca73832bbcc0692751',provenance='PARTIAL_DIAGNOSTIC; inherited objects retained by hash, not rebuilt',worlds=run.get('world_witnesses',[]),ordered_events=ordered,load_from_save_options=options,file_events=run['file_lines'],guard_diagnosis='trap-diagnosis.json',pattern_hits=hits,pattern_hit_limit='Unaligned zero-rich rotation patterns are incidental candidates; position pattern absent',save_checks=checks,neutral_release_observed=run.get('neutral_release_observed',False),stop=dict(returncode=run['returncode'],reason=run['stop_reason'],start=run['start_utc'],end=run['end_utc']),source_save_binding='NOT_DATAFLOW_PROVEN',logical_map_readback='NOT_ACREDITED',applied_transform='NOT_ACREDITED',stable_after_release=False,claims=dict(Normandy=False,restored=False,stable=False,physical_Switch=False),limits=['Pattern matches are candidates only; not deserialization or transform application proof','TheWorld root BIOA_PRO00 alone does not prove logical MapNOR01','No second game attempt; no Switch change or full rebuild'])
(O/'delivery.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(guards=len(guards),pc=hex(pc) if pc else None,symbols=near,runtime_matches_elf=runtime==static if runtime else None,brk=brk,hits=len(hits),worlds=len(result['worlds']))))
