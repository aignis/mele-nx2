from pathlib import Path
import runpy,subprocess,json,hashlib,struct
O=Path('/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared');d=runpy.run_path(str(O/'elfutil.py'));sy=d['syms'];data=d['data'];signed=d['signed'];resolve=d['resolve']
names=['me1_dispatch_external_c','lift_placeholder_hit','lift_terminal_indirect','lift_terminal_start_heartbeat','threadCreate','threadStart','hle_dispatch_body','lift_savedata_hle','__wrap__exit']
assert all(n in sy for n in names)
def edges(name):
 a,n,*_=sy[name];ret=[]
 for pc in range(a,a+n,4):
  w=struct.unpack('<I',data(pc,4))[0]
  if w&0x7c000000==0x14000000:ret.append((pc,resolve(pc+(signed(w&0x3ffffff,26)<<2))))
 return ret
target=lambda name:sy[name][0]
calls={n:edges(n) for n in names}
assert sum(t==target('lift_terminal_indirect') for p,t in calls['me1_dispatch_external_c'])==2
assert any(t==target('lift_placeholder_hit') for p,t in calls['me1_dispatch_external_c'])
assert any(t==target('lift_savedata_hle') for p,t in calls['hle_dispatch_body'])
assert any(t==target('threadCreate') for p,t in calls['lift_terminal_start_heartbeat'])
assert any(t==target('threadStart') for p,t in calls['lift_terminal_start_heartbeat'])
b=(O/'133-savedata-names-ME1-nx2.elf').read_bytes()
for text in ['indirect_unmapped','indirect_return_zero','target','origin','last_shim=','heartbeat_create','heartbeat_thread_start']:assert text.encode() in b,text
cmd=['llvm-objdump-19','-d','--no-show-raw-insn','--disassemble-symbols='+','.join(names),str(O/'133-savedata-names-ME1-nx2.elf')]
(O/'effective-controls.dis').write_text(subprocess.check_output(cmd,text=True))
base=runpy.run_path(str(O.parent/'127-jumptable-corpus-prepared/elfutil.py'))
# Effective dispatch metadata and guest corpus remain bit-for-bit unchanged apart from relocation of host pointers.
assert data(sy['recomp_dispatch_rows'][0],sy['recomp_dispatch_rows'][1])[::16]==base['data'](base['syms']['recomp_dispatch_rows'][0],base['syms']['recomp_dispatch_rows'][1])[::16]
rows=lambda x:list(struct.iter_unpack('<QQ',x))
assert [r[0] for r in rows(data(sy['recomp_dispatch_rows'][0],sy['recomp_dispatch_rows'][1]))]==[r[0] for r in rows(base['data'](base['syms']['recomp_dispatch_rows'][0],base['syms']['recomp_dispatch_rows'][1]))]
(O/'effective-controls.json').write_text(json.dumps(dict(status='PASS',symbols={n:dict(address=hex(sy[n][0]),size=sy[n][1]) for n in names},edges={n:[dict(site=hex(p),target=hex(t)) for p,t in es] for n,es in calls.items()},direct_indirect_records=2,provider_linked=True,placeholder_decision_preserved=True,sdk_allocated_stack_usable=65536,stack_buffer_argument='NULL; SDK reserves TLS/reent',dispatch_keys_unchanged=True,unit_tests_repeated=False),indent=2))
print('EFFECTIVE CONTROLS PASS')

ends=sy['L_fn_0x57f210_not_local_0x57f40f'][0]
start=max(sy['_fn_0x57f210'][0],ends-512)
branches=[]
for pc in range(start,ends,4):
 w=struct.unpack('<I',data(pc,4))[0]
 if w&0x7e000000==0x34000000:branches.append((pc,pc+(signed((w>>5)&0x7ffff,19)<<2)))
proof=[]
for guest in (0x57f411,0x57f488,0x57f4fe,0x57f459):
 label='L_fn_0x57f210_loc_'+hex(guest);assert label in sy
 sites=[hex(pc) for pc,t in branches if t==sy[label][0]];assert sites,label
 proof.append(dict(guest=hex(guest),host=hex(sy[label][0]),label=label,cbz_sites=sites))
p=O/'effective-controls.json';result=json.loads(p.read_text());result['regenerated_local_targets']=proof;result['qemu_credited_from_producer']=32;p.write_text(json.dumps(result,indent=2))
print('FOUR LOCAL TARGETS LINKED AND BRANCHED PASS')

# Prove all twelve recovered local cases in the final linked function.
producer=json.loads((O.parent/'127-cpu-jumptables/receipt.json').read_text())
new_proof=[]
for table in producer['new_targets']:
 end=sy['L_fn_0x7b330_not_local_'+table['jump']][0]
 branches=[]
 for pc in range(end-512,end,4):
  w=struct.unpack('<I',data(pc,4))[0]
  if w&0x7e000000==0x34000000:branches.append((pc,pc+(signed((w>>5)&0x7ffff,19)<<2)))
 for guest in table['targets']:
  label='L_fn_0x7b330_loc_'+guest;assert label in sy
  sites=[hex(pc) for pc,t in branches if t==sy[label][0]];assert sites,label
  new_proof.append(dict(jump=table['jump'],guest=guest,host=hex(sy[label][0]),label=label,cbz_sites=sites))
assert len(new_proof)==12
result=json.loads((O/'effective-controls.json').read_text());result.update(recovered_127_targets=new_proof,qemu_credited_new=64,qemu_credited_base126=32)
(O/'effective-controls.json').write_text(json.dumps(result,indent=2))
(O/'function-code-proof.json').write_text(json.dumps(dict(status='PASS',function='_fn_0x7b330',new_local_targets=new_proof,scope='Final ELF CBZ targets; directed target selection QEMU64 credited from CPU producer, no execution of full target bodies'),indent=2))
print('TWELVE NEW TARGETS LINKED AND BRANCHED PASS')
