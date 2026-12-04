from pathlib import Path
import sys,json,hashlib,re,struct,subprocess,bisect
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3216';O=R/'out/t3223';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=json.loads((C/'delivery.json').read_text())['files'];assert all(sha(f['path'])==f['sha256']for f in files)
elf=C/'switch-nx2.elf';binary,sections,syms,ph=read(elf);assert sha(C/'T3158-T3216-ME1.nro')=='47722327a62f933d04f7b3149614aadc62c4a0c50491a1191263503436fb313a'
absent=[n for n in syms if n in ['memory_lock','lift_memory_sample','__wrap_malloc','__wrap_free']or (n.startswith('lift_job_memory')and syms[n][0]&15!=4)];assert not absent,absent
link=(C/'run-link.sh').read_text();wraps=re.findall(r'--wrap=[^\s]+',link);assert not any(re.search(r'--wrap=(malloc|calloc|free|_malloc_r)',s)for s in wraps)
m=(C/'switch.map').read_text().splitlines();boundary=next(i for i,l in enumerate(m)if 'Linker script and memory map'in l)
_,job_sections,_,_=read(R/'out/t3192-build/lift_job_memory.o');assert not any(n.startswith('.gnu.lto')for n in job_sections)
job=[dict(line=i+1,text=l)for i,l in enumerate(m)if 'out/t3192-build/lift_job_memory.o' in l and i<boundary];assert job
OBJDUMP='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
def dis(name):
 _,_,_,start,size=syms[name];assert start and size
 cmd=[OBJDUMP,'-d','--start-address='+hex(start),'--stop-address='+hex(start+size),str(elf)];text=subprocess.check_output(cmd,text=True);p=O/(name+'.asm');p.write_text(text);return text
heap=dis('lift_fast_heap_malloc');assert '<mutexLock>' in heap and 'lift_frame_wait_' not in heap and '<lift_heap_malloc>' in heap
mutex=dis('mutexLock');assert 'lift_frame_wait_' not in mutex
host=dis('malloc');assert '<mi_malloc>' in host
for name in ['_malloc_r','lift_heap_dispatch_op','lift_heap_dispatch','hle_dispatch_route'] :dis(name)
# Decode only direct B/BL references to the linked allocation endpoints.
targets={syms[n][3]:n for n in ['lift_fast_heap_malloc','lift_heap_dispatch_op','malloc']};calls={n:[]for n in targets.values()}
for seg in ph:
 if seg[0]!=1 or not seg[1]&1:continue
 for off,(word,) in enumerate(struct.iter_unpack('<I',binary[seg[2]:seg[2]+seg[5]-(seg[5]%4)])):
  if word&0x7c000000!=0x14000000:continue
  imm=word&0x3ffffff;imm=imm-(1<<26)if imm&(1<<25)else imm;address=seg[3]+off*4;dest=address+imm*4
  if dest in targets and len(calls[targets[dest]])<6:calls[targets[dest]].append(address)
# Keep a short original disassembly around each direct call as evidence.
for name,addresses in calls.items():
 for i,address in enumerate(addresses[:2]):
  text=subprocess.check_output([OBJDUMP,'-d','--start-address='+hex(address-16),'--stop-address='+hex(address+12),str(elf)],text=True);(O/f'{name}-caller-{i}.asm').write_text(text)
assert calls['malloc']
# Heap endpoints are cached function pointers, so absence of direct BL is expected.
pointers={}
for name in ['lift_fast_heap_malloc','lift_heap_dispatch_op']:
 value=struct.pack('<Q',syms[name][3]);positions=[];start=0
 while True:
  at=binary.find(value,start)
  if at<0:break
  if at%8==0:positions.append(hex(at))
  start=at+1
 assert positions,(name,'no linked function address');pointers[name]=positions
for name in ['host_shim_hit_inner','lift_patch_imports','lift_heap_dispatch_op.part.0']:
 if name in syms:dis(name)
assert all(sha(f['path'])==f['sha256']for f in files)
result=dict(task='T3223',status='LINKED_MEMORY_PATH_UNINSTRUMENTED_CANDIDATE_UNCHANGED',artifacts=files,wraps=wraps,job_memory_discarded_map_rows=job,direct_calls={k:[hex(a)for a in v]for k,v in calls.items()},indirect_endpoint_pointer_file_offsets=pointers,addresses={n:hex(syms[n][3])for n in ['lift_fast_heap_malloc','lift_heap_dispatch_op','mutexLock','malloc','mi_malloc']},conclusion=['T3192 job-memory functions and data discarded by gc-sections, not inlined into retained members: no LTO object and no retained symbols/callers; MEMTRACE heap wraps absent.','Guest allocation path reaches inherited t2309-f3/lift_heap.o. Inlined LiftMutex adapter calls mutexLock without frame-wait hooks; SDK mutexLock is also uninstrumented.','Host malloc/_malloc_r branch directly to libounce mimalloc; job-memory wrappers are not in the path. This does not claim allocator-internal locks have been exhaustively classified.'],reader=['LF_LOCK records cover only actual linked hook sites. Zero LOCK is not proof of no memory contention.','Guest heap waits on this route stay in unattributed main wall/CPU, with endpoint totals retained; never relabel as game work or infer zero wait.','The discarded job-memory accounting lock is absent, not a live uninstrumented copy; host and guest allocator internals remain outside that coverage.'])
(O/'evidence.json').write_text(json.dumps(result,indent=2));p=W/'metadata/tasks/T3223/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(dict(task='T3223',status=result['status'],nro_sha256=files[-1]['sha256'],evidence='out/t3223/evidence.json',evidence_sha256=sha(O/'evidence.json'),script_sha256=sha(Path(__file__)),direct_calls=result['direct_calls'],reader=result['reader']),indent=2));print(json.dumps(dict(status=result['status'],direct_calls=result['direct_calls'],addresses=result['addresses']),indent=2))
