"""Capture provenance audit; no mapping, replay, resource synthesis or rebuild."""
from pathlib import Path
import hashlib,json,subprocess,struct,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3415';BASE='506238816c9fae32768354fa0b1a5591f562cff0'
def h(p):
 d=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):d.update(b)
 return d.hexdigest()
def gitblob(path):return subprocess.check_output(['git','-C',str(R),'show',BASE+':'+path])
# Reuse T3410's metadata reader and bit-field checks without scanning other files.
recipe=subprocess.check_output(['git','-C',str(R),'show','d7a746f5:scripts/t3410/coverage.py'],text=True);ns={};exec(recipe.lstrip('\ufeff')[:recipe.lstrip('\ufeff').index('paths=[]')],ns);Cap=ns['Cap']
# The reused reader has its own output constant; restore this task's destination.
rows=json.loads((R/'out/t3410/coverage.json').read_text());five=[x for x in rows if x.get('captured_sync_coverage')];assert len(five)==5
producer=gitblob('runtime/bare/gnm/gnm_driver.c');ps=producer.decode();assert ps.count('zero_label_guest')==3;assert 'static uint64_t zero_label_guest;'in ps
signature=struct.pack('<7I',0xc0053c00,0x13,0,0,0,0xffffffff,10);sources=[]
for gp in ['runtime/bare/gnm/gnm_driver.c','runtime/switch/source/lift_videoout.c','runtime/switch/source/lift_dispatch.c','docs/13-runtime-executable.md']:
 data=gitblob(gp);sources.append(dict(repo=str(R),commit=BASE,path=gp,sha256=hashlib.sha256(data).hexdigest()));(O/Path(gp).name).write_bytes(data)
assert 'case IT_WAIT_REG_MEM:'not in ps[ps.index('static void process_locked'):ps.index('static void process(')],'Re-evaluate historical WAIT handling'
result=[]
for row in five:
 p=Path(row['path']);cap=Cap(p);waits=row['below_harness_effects'];assert len(waits)==1 and waits[0]['address']==0 and waits[0]['wait_function']==3;addr=waits[0]['packet_address'];packet=cap.read(addr,28);assert packet==signature,'producer signature mismatch';cap.f.close();digest=h(p)
 result.append(dict(path=str(p),bytes=p.stat().st_size,sha256=digest,metadata_sha256=row['metadata_sha256'],command_reads_sha256=row['command_reads_sha256'],ranges=row['ranges'],submits=row['submits'],null_wait=dict(packet_address=addr,bytes=28,sha256=hashlib.sha256(packet).hexdigest(),matches_historical_InsertWaitFlipDone=True,function='Equal',memory_address=0,reference=0,mask='0xffffffff',poll_interval=10),exact_run_source_object_binding='Not found: no receipt binding these snapshot bytes to an ELF, source commit, invocation and physical device'))
 print('HASHED',p,digest,flush=True)
# Preserve matching recipe sections with line numbers rather than undocumented ancestry claims.
lines=ps.splitlines();snippets={}
for name,needle,count in [('writer','static void full_capture(',39),('wait_producer','} else if (IS("InsertWaitFlipDone"))',12),('minimal_cp','static void process_locked(',65)]:
 i=next(i for i,s in enumerate(lines)if needle in s);snippets[name]='\n'.join(f'{j+1}: {lines[j]}'for j in range(i,min(i+count,len(lines))))
(O/'producer-sections.json').write_text(json.dumps(snippets,indent=2))
receipt=dict(task='T3415',status='HISTORICAL_HLE_CAPTURE_FAMILY_IDENTIFIED_NOT_PHYSICAL_F4_CONTROL',sources=sources,captures=result,unique_full_capture_hashes=len({x['sha256']for x in result}),recipe=dict(path='runtime/bare/gnm/gnm_driver.c',snapshot_writer='full_capture called by submit_locked before the minimal CPU command processor; semihosting ME1FRAME v1 snapshot',wait_producer='InsertWaitFlipDone emits exactly seven matching words using static zero_label_guest implicitly zero-initialized, with no label allocation or later assignment',historical_wait_handling='Minimal CP has no WAIT_REG_MEM case; default skips the wait. Guest addresses are offsets in guest[], so guest offset zero is not a host null pointer there',current_replay='Identity-address MemoryManager excludes addresses below 0x400000; interpreting the same WAIT as a real VideoOut fence is not equivalent',current_switch='lift_dispatch routes InsertWaitFlipDone to lift_videoout.c, whose labels are real guest addresses'),classification='Existing game-runtime snapshots with HLE-generated commands and a synthetic zero VideoOut label; not authenticated physical PS4/F4 command-stream controls',limits=['Producer signature and snapshot family are accredited; exact generating run/ELF/source commit is not bound to each file','File equality cannot establish when, where or with which device the snapshot was generated','Documentation P-D40 describes this historical capture family but its recorded sizes differ from the current files','No capture was mapped, executed, filled, modified or combined; no bank rebuilt','F4 equivalence and F4-22 reproduction remain separate pending gates'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print('DONE five captures; unique full hashes',receipt['unique_full_capture_hashes'])
