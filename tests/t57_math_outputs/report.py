from pathlib import Path
import json,hashlib,subprocess,sys,tarfile,gzip,io,shutil
r=Path(__file__).resolve().parents[2];e=Path(sys.argv[1]);o=r/'docs/reports/t57-math-outputs';o.mkdir(parents=True,exist_ok=True)
def write(name,value):(o/name).write_text(json.dumps(value,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
subprocess.run(['python3','-B',str(r/'tests/t57_math_outputs/audit.py'),str(o)],check=True)
for part,file,out in [('unit-first','results.json','unit-results.json'),('vulkan-first','results.json','vulkan-results.json'),('sdk','isa.json','sdk-isa.json'),('components','results.json','component-results.json')]:
 a=json.loads((e/part/file).read_text())
 if isinstance(a,list):assert all(x['rc']==x.get('expected',0) for x in a if 'rc' in x)
 shutil.copyfile(e/part/file,o/out)
bindings=[]
for arch,nm in [('host','nm'),('aarch64','aarch64-linux-gnu-nm')]:
 obj=e/'unit-first'/(arch+'-model-math.o');commands=[[nm,'-g','--defined-only',str(obj)],[nm,'-u',str(obj)]];texts=[subprocess.check_output(cmd,text=True) for cmd in commands]
 defined=[line.split()[-1] for line in texts[0].splitlines() if line.strip()];undefined=[line.split()[-1] for line in texts[1].splitlines() if line.strip()]
 assert 't57_model_dispatch_frame' in defined and 't57_model_guest' in undefined
 assert not any(name=='guest' or name.startswith('mth_') or name.startswith('me1_math_dispatch') for name in defined+undefined)
 assert 'lift_vc_memory_write_acquire' not in undefined and 'lift_vc_memory_write_release' not in undefined
 bindings.append(dict(arch=arch,commands=commands,defined=defined,undefined=undefined))
(e/'unit-first/model-bindings.json').write_text(json.dumps(bindings,indent=2)+'\n');write('model-bindings.json',bindings)
u=json.loads((o/'unit-results.json').read_text());v=json.loads((o/'vulkan-results.json').read_text())
assert len(u)==350 and sum(x['expected']==77 for x in u)==168 and sum(x['expected']==78 for x in u)==56
assert len(v)==200 and sum(x['exit']==42 for x in v)==88
assert all(x['mismatching_bytes']==0 if x['exit']==0 else x['mismatching_bytes']>0 for x in v)
write('pending-writers.json',dict(host_writers_complete=False,assigned_math_output_writers_closed=True,libm_guest_outputs_complete=True,pending_in_assigned_scope=[],covered_entries=['frexp','frexpf','modf','modff','sincos','sincosf'],previous_endptr_coverage='T56 / 6ada75f4, unchanged in this delta',remaining=[
 dict(path='runtime/bare/libc_shims.c',entries=['printf/wprintf buffer families','__cxa_guard_acquire/release/abort','stream and ctype outputs','service outputs','direct memory mapping outputs'],output='other T47/T48 writer families outside this delta'),
 dict(path='runtime/host',entries=['paced PC audio backend'],output='two deferred T50 outputs'),
 dict(path='final Switch ELF/map',entries=['generated shims','transitive callbacks','host/asynchronous writers'],output='full inventory and exact provider/link closure still pending')],limitations=[
 'No new NRO, Horizon/NVK execution, menu or FPS measurement.',
 'Numerical kernels and legacy FP special-value behavior are preserved rather than replaced.',
 'modff is implemented and protected but is not present in the inspected import map.',
 'Disjoint sin/cos outputs publish in two ordered transactions; overlapping outputs publish under one exact union reservation.',
 'Runtime provider closure and overhead require the exact final Switch ELF/map and hardware execution.']))
(o/'stack-usage.txt').write_text(''.join('FILE '+p.name+'\n'+p.read_text() for p in sorted((e/'sdk').glob('*.su'))))
source_paths=[r/'runtime/host/Makefile',r/'runtime/switch/Makefile.runtime-lift',r/'tests/hle/libm_test.c',r/'runtime/bare/libc_shims.c',r/'runtime/bare/hle_service_locks.h',r/'runtime/bare/hle_call.h',r/'runtime/bare/libm_shims.c',r/'runtime/switch/source/lift_sync.c',r/'runtime/switch/source/lift_sync.h',r/'runtime/switch/source/lift_guest_write.h',r/'runtime/switch/source/lift_dispatch.c',r/'runtime/switch/source/lift_fast_libc.c',r/'runtime/host/host_libc_patch.sed',r/'runtime/host/host_io_patch.sed',r/'tests/t51_fios_publication/prepare.py',r/'tests/t37_readback/bank.cpp',r/'tests/t40_guest_store/rpc_parent.inc',r/'scripts/gen_fast_trampoline.py',r/'scripts/t8b_audit_switch_tls.py',*sorted((r/'tests/t57_math_outputs').iterdir())]
write('source-hashes.json',{str(p.relative_to(r)):sha(p) for p in source_paths if p.is_file()})
parts=['unit-first','vulkan-first','sdk','components'];files=[];artifacts={}
for part in parts:
 for p in sorted((e/part).rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(e)
  if p.parent==e/part:
   if p.suffix in ('.o','.a') or not p.suffix:artifacts[str(rel)]=dict(bytes=p.stat().st_size,sha256=sha(p))
   if p.suffix in ('.log','.json','.c','.cpp','.h','.S','.su','.txt'):files.append(p)
  elif p.name in ('expected.bin','final.bin'):files.append(p)
write('artifact-hashes.json',artifacts)
write('evidence-hashes.json',{str(p.relative_to(e)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in files})
with (o/'evidence.tar.gz').open('wb') as raw:
 with gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,filename='') as compressed:
  with tarfile.open(fileobj=compressed,mode='w') as tar:
   for p in files:
    data=p.read_bytes();info=tarfile.TarInfo(str(p.relative_to(e)));info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
with tarfile.open(o/'evidence.tar.gz','r:gz') as tar:
 hashes=json.loads((o/'evidence-hashes.json').read_text());assert set(tar.getnames())==set(hashes)
 for item in tar:assert hashlib.sha256(tar.extractfile(item).read()).hexdigest()==hashes[item.name]['sha256']
print('REPORT PASS',len(files),'evidence files',len(artifacts),'artifacts', (o/'evidence.tar.gz').stat().st_size,'compressed bytes')
