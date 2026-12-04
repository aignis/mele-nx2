"""Verify historical identity, live thread coverage and the bounded core."""
from pathlib import Path
import subprocess,os,json,hashlib,re,gzip,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3384';L=O/'limited';B=Path('/tmp/me1-build/t3384/debugger');B.mkdir(parents=True,exist_ok=True);h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in (L/'debugger').glob('*.deb'):subprocess.run(['dpkg-deb','-x',str(p),str(B/'root')],check=True)
env=dict(os.environ,LD_LIBRARY_PATH=str(B/'root/usr/lib/x86_64-linux-gnu'),DEBUGINFOD_URLS='');rec=json.loads((L/'capture.json').read_text());old=json.loads((R/'out/t2765/result.json').read_text());assert rec['gdb_rc']==0 and rec['core_exists'];assert h(old['command'][0])==rec['binary_sha256']==old['binary_sha256'];assert h(old['command'][1])==rec['capture_sha256']==old['capture_sha256']
s=(L/'gdb.log').read_text(errors='replace');listed=set(re.findall(r'^\s*\*?\s*(\d+)\s+Thread 0x',s,re.M));stacked=set(re.findall(r'^Thread (\d+) \(Thread',s,re.M));assert listed==stacked and len(stacked)>0
part=s[s.index('Thread 5 ('):s.index('Thread 4 (')];assert all(x in part for x in ['in free ()','Sirit::Module::~Module()','EmitSPIRV','PipelineCache::CompileModule','DispatchDirect'])
asm=(O/'module-destructor.asm').read_text();assert 'mov    0xd0(%rdi),%rdi' in asm and '342e685:' in asm and 'call   27bb260 <_ZdlPvm$plt>' in asm
owner=int(re.findall(r'^rbx\s+(0x[0-9a-f]+)',s,re.M)[-1],16);mem=re.findall(r'^(0x[0-9a-f]+):\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)',s,re.M);fields=next((int(a,16),int(b,16))for address,a,b in mem if int(address,16)==owner+0xd0);pointer=fields[0]
maps=[]
for m in re.finditer(r'^\s*(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(\S+)(.*)$',s,re.M):
 a,b=int(m[1],16),int(m[2],16)
 if a<=owner<b or a<=pointer<b:maps.append(dict(start=hex(a),end=hex(b),permissions=m[5],file=m[6].strip(),contains_owner=a<=owner<b,contains_freed_pointer=a<=pointer<b))
assert any(x['contains_owner'] and x['contains_freed_pointer'] for x in maps)
core=L/'replay.core';assert core.read_bytes()[:4]==b'\x7fELF';check=L/'core-reload.log'
with check.open('w')as log:p=subprocess.run([str(B/'root/usr/bin/gdb'),'-nx','-batch','-ex','set debuginfod enabled off','-ex','info threads','-ex','info registers',old['command'][0],str(core)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
assert p.returncode==0;reload=check.read_text(errors='replace');assert set(re.findall(r'^\s*\*?\s*\d+\s+LWP (\d+)',reload,re.M))==set(re.findall(r'^Thread \d+ \(Thread 0x[0-9a-f]+ \(LWP (\d+)\)',s,re.M))
with core.open('rb') as src,(L/'replay.core.gz').open('wb') as dst:
 with gzip.GzipFile(fileobj=dst,mode='wb',mtime=0)as z:shutil.copyfileobj(src,z)
d=dict(task='T3384',status='CALL_AND_OWNING_MODULE_IDENTIFIED_CORE_LIMITED',binary=dict(path=old['command'][0],sha256=rec['binary_sha256']),capture=dict(path=old['command'][1],sha256=rec['capture_sha256']),live_threads=len(stacked),all_live_threads_have_backtraces=True,core_reload_threads=len(stacked),abort_thread='shadPS4:GpuComm',call_chain=['free','Sirit::Module::~Module()+0x2a','Shader::Backend::SPIRV::EmitSPIRV','Vulkan::PipelineCache::CompileModule','DispatchDirect'],deallocation=dict(call_rva='0x342e685',return_rva='0x342e68a',operation='sized operator delete invoked with pointer loaded from Module+0xd0',module_this=hex(owner),pointer=hex(pointer),same_vma=maps),core_scope=rec['core_scope'],full_core_blocker=json.loads((O/'core-blocker.json').read_text()),limits=['Default gcore was interrupted while scanning roughly 85 TiB of reserved anonymous virtual memory; GDB removed the incomplete core automatically','Bounded core excludes anonymous stacks/heap; use live all-thread backtraces and object dump in limited/gdb.log, not core for owner memory','Allocation site and cause of corruption are not established; no EOP causality or GPU lifetime inference','No F4 equivalence, F4-22 reproduction or resource versions established; variants remain outside console'],artifacts=[dict(path=str(p.relative_to(R)),sha256=h(p),bytes=p.stat().st_size)for p in [O/'gdb.log',O/'module-destructor.asm',L/'gdb.log',L/'capture.json',core,L/'replay.core.gz',check]])
(O/'receipt.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS identity,',len(stacked),'live stacks and core threads, Module+0xd0 deletion; bounded core',core.stat().st_size,flush=True)
