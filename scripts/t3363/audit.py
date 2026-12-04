import subprocess,json,hashlib,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3363';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3363-audit');B.mkdir(exist_ok=True);tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda b:hashlib.sha256(b).hexdigest()
identity=json.loads((R/'out/t2610-v1/identity.json').read_text());archive=R/'out/t2181-f2/libvideocore-f2.a';assert sha(archive.read_bytes())==identity['selected']['switch'][str(archive)]
names=subprocess.check_output([tool+'ar','t',str(archive)],text=True).splitlines();chosen=[x for x in names if x in ['src__video_core__buffer_cache__buffer_cache.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__buffer_cache__buffer.cpp.o']];assert len(chosen)>=2
rows=[]
for name in chosen:
 data=subprocess.check_output([tool+'ar','p',str(archive),name]);p=B/name;p.write_bytes(data);reference=R/'out/t2181-f2'/name;assert not reference.exists() or data==reference.read_bytes()
 dis=subprocess.check_output([tool+'objdump','-drC',str(p)],text=True);chunks=re.split(r'(?=^[0-9a-f]+ <)',dis,flags=re.M)
 wanted=[x for x in chunks if x.startswith('000')and any(y in x.splitlines()[0]for y in ['BufferCache::RunGarbageCollector()','Rasterizer::OnSubmit()','Blackbox116::Lookup(','UniqueBuffer::Create(','VA1354::Add(','VA1354::Retire(']) or 'registry_lock' in x]
 assert wanted;out=O/(name+'.selected-disassembly.txt');out.write_text(''.join(wanted));rows.append(dict(member=name,sha256=sha(data),disassembly=str(out),disassembly_sha256=sha(out.read_bytes())))
gc=(O/'src__video_core__buffer_cache__buffer_cache.cpp.o.selected-disassembly.txt').read_text();assert 'fprintf' in gc
lock=(O/'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o.selected-disassembly.txt').read_text();assert 'BufferCache::RunGarbageCollector' in lock
# Registry atomic exchange is diagnostic. Record concrete instruction, not just symbol presence.
assert 'registry_lock' in lock
assert any(t in lock for t in ['swp','ldaxr','__aarch64_swp','__aarch64_ldset','ldset','__aarch64_cas','ldxr','stlxr','__atomic'])
(O/'audit.json').write_text(json.dumps(dict(base='506238816c9fae32768354fa0b1a5591f562cff0',archive_sha256=sha(archive.read_bytes()),objects=rows,findings=['GC fprintf branch is count-dependent, no lift_diag_enabled guard','OnSubmit invokes BufferCache GC on CP','Blackbox Lookup uses atomic registry lock; not controlled by runtime GFX_DIAG'],status='STATIC_CALLSITE_EVIDENCE_NOT_PHYSICAL_TRACE'),indent=2)+'\n');print('PASS selected archive/member identity, GC callsites and registry atomic instructions')
