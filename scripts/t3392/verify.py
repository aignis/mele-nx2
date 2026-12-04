"""Verify coherent closure provenance, actual compiler layouts and observed run."""
from pathlib import Path
import subprocess,json,hashlib,re,gzip,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3392';BASE='506238816c9fae32768354fa0b1a5591f562cff0'
def h(p):
 d=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):d.update(b)
 return d.hexdigest()
d=json.loads((O/'objects.json').read_text());assert len(d['objects'])==38;assert sum(x['group']=='sirit' for x in d['objects'])==19
family=subprocess.check_output(['git','-C',str(R),'show',BASE+':renderer/base133/base/sirit/sirit.h']);fh=hashlib.sha256(family).hexdigest();entries=0;blobs={};external=0
for row in d['objects']:
 assert h(row['path'])==row['sha256']and h(row['receipt'])==row['receipt_sha256'];q=json.loads(Path(row['receipt']).read_text());digest=q['receipt_digest_sha256'];body={k:v for k,v in q.items()if k!='receipt_digest_sha256'};assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest;assert q['compile_returncode']==0 and q['object']['sha256']==row['sha256'];headers=[x for x in q['headers']if x['git_path']=='renderer/base133/base/sirit/sirit.h'];assert len(headers)==1 and headers[0]['sha256_before']==fh
 for x in q['sources']+q['headers']:
  assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256'];key=(x['repo'],x['commit'],x['git_path'])
  if key not in blobs:blobs[key]=hashlib.sha256(subprocess.check_output(['git','-C',key[0],'show',key[1]+':'+key[2]])).hexdigest()
  assert blobs[key]==x['sha256_before'];entries+=1
 external+=len(q['uncredited_dependencies'])
# Both sets must report the same base-class size and vector offset from actual compiles.
def record(path,name):
 parts=re.split(r'\*\*\* Dumping AST Record Layout',path.read_text());a=[p for p in parts if re.search(r'^\s*0 \| class '+re.escape(name)+r'\s*$',p,re.M)];assert len(a)==1;return a[0]
native=record(O/'sirit__src__sirit.cpp.log','Sirit::Module');consumer=record(O/'shader_recompiler__backend__spirv__spirv_emit_context.cpp.log','Sirit::Module');context=record(O/'shader_recompiler__backend__spirv__spirv_emit_context.cpp.log','Shader::Backend::SPIRV::EmitContext')
for s in [native,consumer]:assert '[sizeof=200,' in s and re.search(r'^\s*176 \|.*deferred_phi_nodes',s,re.M)
assert re.search(r'^\s*200 \|   Info & info',context,re.M) and re.search(r'^\s*208 \|   const RuntimeInfo & runtime_info',context,re.M)
(O/'layouts.txt').write_text('NATIVE MODULE'+native+'\nCONSUMER MODULE'+consumer+'\nCONTEXT'+context)
# Existing dependency database and preserved native recipes independently give 19 consumers.
blocks=(O/'existing-sirit-deps.txt').read_text().split('\n\n');expected={b.splitlines()[0].split(': #deps',1)[0].split('CMakeFiles/shadps4.dir/src/',1)[1][:-2]for b in blocks if b.startswith('CMakeFiles/shadps4.dir/src/')};assert expected=={r['name']for r in d['objects']if r['group']=='consumer'}
link=json.loads((O/'link.json').read_text());assert h(O/'replay-coherent')==link['binary_sha256'];assert all(h(x['path'])==x['sha256']for x in link['inputs']);assert 'externals/sirit/src/libsirit.a' not in link['command'];assert len(subprocess.check_output(['/usr/bin/llvm-ar-19','t',str(O/'libsirit-coherent.a')],text=True).splitlines())==19
for row in d['objects']:
 if row['group']=='consumer':assert row['old_object']not in link['command']and link['command'].count(row['path'])==1
names=['Sirit::Module::Module(unsigned int)','Sirit::Module::~Module()','Shader::Backend::SPIRV::EmitContext::EmitContext(Shader::Profile const&, Shader::RuntimeInfo const&, Shader::Info&, Shader::Backend::Bindings&)']
for i,n in enumerate(names):
 s=subprocess.check_output(['objdump','-dC','--disassemble='+n,str(O/'replay-coherent')],text=True);(O/('selected-'+str(i)+'.asm')).write_text(s)
 if i==1:assert '0xb0(' in s
run=json.loads((O/'run.json').read_text());old=json.loads((R/'out/t2765/result.json').read_text());assert h(old['command'][0])==old['binary_sha256']==run['historical_binary_sha256'];assert h(old['command'][1])==old['capture_sha256']==run['capture_sha256'];assert run['binary_sha256']==link['binary_sha256']
sout=(O/'replay.stdout').read_text(errors='replace');serr=(O/'replay.stderr').read_text(errors='replace');assert 'free(): invalid pointer'not in sout+serr;assert 'SRT_PARITY calls=20 differences=0' in serr and 'T8_DRAIN_IMAGE op=present' in serr;assert 'd.getVkHeaderVersion() == VK_HEADER_VERSION' in serr and run['rc']==-6 and not run['timeout']
for name in ['replay.stdout','replay.stderr']:
 with (O/(name+'.gz')).open('wb')as f:
  with gzip.GzipFile(fileobj=f,mode='wb',mtime=0)as z:z.write((O/name).read_bytes())
licenses=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals/sirit/LICENSE.txt');(O/'Sirit-LICENSE.txt').write_bytes(licenses.read_bytes())
repo_ids=[]
for repo,commit in sorted({(x[0],x[1])for x in blobs}):repo_ids.append(dict(repo=repo,compiled_commit=commit,observed_worktree_state=subprocess.check_output(['git','-C',repo,'status','--porcelain','--untracked-files=no'],text=True),sources_frozen_from_git_archive=True))
result=dict(task='T3392',status='COHERENT_SIRIT_LAYOUT_FIXED_REPLAY_ABORTS_VULKAN_HEADER_VERSION_NOT_R0_PASS',base=BASE,repositories=repo_ids,rebuilt_objects=38,consumer_objects=19,sirit_objects=19,common_sirit_header_sha256=fh,git_entries_verified=entries,unique_git_blobs=len(blobs),external_dependency_occurrences_retained_by_hash_without_git=external,layout=dict(module_bytes=200,vector_offset=176,context_info_offset=200,context_runtime_info_offset=208),run=run,observed=dict(invalid_free=False,progress='20 SRT parity calls, zero differences; reached present image_id=6',remaining_abort='vk::CommandBuffer::copyImageToBuffer: d.getVkHeaderVersion() == VK_HEADER_VERSION',eop_unmapped_preserved=True),inherited_link_inputs=sum(x['scope'].startswith('inherited')for x in link['inputs']),attribution=dict(project='Sirit',authors='sirit contributors; copyright 2019 sirit',license='BSD-style terms; exact license retained in Sirit-LICENSE.txt'),limits=['No production runtime or NRO changed','Unchanged link inputs retained by hash; no global source-to-object provenance PASS','No EOP workaround or Vulkan assertion workaround applied','No F4 equivalence, F4-22 reproduction or versioned-resource coverage established; R0 not PASS'],finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),disk_free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},artifacts=[dict(path=str(p.relative_to(R)),sha256=h(p),bytes=p.stat().st_size)for p in O.iterdir()if p.is_file()and p.name!='receipt.json'])
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS coherent 38-object closure, Module=200/vector=176, no invalid free; separate Vulkan version abort; R0 pending',entries,'Git entries',flush=True)
