"""Package accredited inputs and directed equivalence; whole-game acceptance remains separate."""
from pathlib import Path
import hashlib,json,subprocess,sys,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2273-jump-metadata';P=O
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compute_receipt_digest
sys.path.insert(0,str(W/'scripts'));from cpu_abi import ABI_ID,tags
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
sw=read(O/'corpus-receipt.json');th=read(O/'thor-corpus-receipt.json');g=read(P/'generation.json');t=read(P/'transforms.json');d=read(O/'dispatch-generation.json');syn=read(R/'out/t2256-f3-complete/guest_modules_synth.compile.json')
linked=read(O/'thor-manifest.json');assert sha(linked['binary']['path'])==linked['binary']['sha256']
assert sw['object_count']==th['object_count']==466 and sw['preserved_objects']==196
assert g['generator_commit']=='42b08eee31bc14a1cd2df8155d0d7e81ca4c4423' and g['returncode']==0 and g['profiler'] is False
transforms=[]
for path,configuration,command in [('tools/macho_asm_to_elf.py',{'convert_all_466':True},t['conversions'][0]['command']),('tools/rewrite_flagm2.py',{'entry_stats':True},t['flagm2_command']),('scripts/t2273/tag_abi.py',{'numbered_only':True,'preserved_by_source_object_hash':196},['python3','scripts/t2273/tag_abi.py','INPUT','OUTPUT'])]:
 blob=subprocess.check_output(['git','-C',str(W),'show',t['game_commit']+':'+path]);assert hashlib.sha256(blob).hexdigest()==t['tools'][path]
 transforms.append(dict(path=path,commit=t['game_commit'],sha256=t['tools'][path],configuration=configuration,command=command))
for x,configuration in [(syn['transformations'][0],{'synthetic_only':True,'code_bytes_unchanged':True}),(d,{'dispatch_all_466':True,'entries':th['dispatch_entries']})]:
 z=x['script'];assert z['git_blob_sha256']==z['sha256_before']==z['sha256_after'];transforms.append(dict(path=z['git_path'],commit=z['commit'],sha256=z['sha256_before'],configuration=configuration,command=x['command']))
transform_sha=hashlib.sha256(json.dumps(transforms,sort_keys=True,separators=(',',':')).encode()).hexdigest();targets={}
for target,rows in [('switch',sw['rows']),('thor',th['rows'])]:
 output=[];support=[]
 allrows=rows+[x for x in th['support'] if x['target']==target]
 for x in allrows:
  obj=Path(x['object']);cr=Path(x['compile_receipt']);r=read(cr);assert sha(obj)==x['object_sha256']==r['object']['sha256'] and sha(cr)==x['compile_receipt_sha256'];assert r['compile_returncode']==0 and r['receipt_digest_sha256']==compute_receipt_digest(r)
  assert tags(obj)==[ABI_ID]
  s=r['sources'][0];assert s['sha256_before']==s['sha256_after']==sha(s['local_path'])
  source_sha=x.get('source_sha256',s['sha256_before']);assert source_sha==s['sha256_before']
  bound=dict(schema=1,generation_id=sha(P/'generation.json'),generator_commit=g['generator_commit'],transformations_sha256=transform_sha,profiler=False,target=target,member=x['name'],object_sha256=sha(obj),compile_returncode=r['compile_returncode'],command=r['command'],toolchain=r['toolchain'],source_sha256=source_sha,compiler_receipt=str(cr),compiler_receipt_sha256=sha(cr),compiler_receipt_digest_sha256=r['receipt_digest_sha256'],note='Binding envelope derived from unchanged compiler-produced receipt; does not replace it or claim semantic acceptance.')
  rp=O/'bindings'/target/(x['name']+'.json');save(rp,bound);entry=dict(member=x['name'],path=str(obj),sha256=sha(obj),receipt=str(rp),receipt_sha256=sha(rp));(support if x in allrows[len(rows):] else output).append(entry)
 assert len(output)==466 and len(support)==1
 targets[target]=dict(objects=output,support=support)
for a,b in zip(sorted(sw['rows'],key=lambda x:x['name']),sorted(th['rows'],key=lambda x:x['name'])):assert a['name']==b['name'] and a['source_sha256']==b['source_sha256']
manifest=dict(schema=1,task='T2273',status='COMPILE_INPUTS_COMPLETE_DIRECTED_QEMU64_PASS_NORMANDY_PENDING',generation_id=sha(P/'generation.json'),profiler=False,parity=True,generator=dict(commit=g['generator_commit'],remote_commit=g['generator_commit'],configuration=dict(PF_liveness=True,CF_OF_AF_conservative=True,saved_CFG_boundaries=True,context_helper='_recomp_guest_context_v2',profiler=False),command=g['command'],toolchain=dict(version='go1.27.4',target='windows/amd64',binary_sha256=g['generator_executable_sha256'],vcs_modified=True,source_manifest_sha256=sha(P/'generator-sources.json'),source_manifest_scope='Tracked Go sources and module files matched committed blobs at generation; see manifest; vcs.modified metadata remains explicit.')),transformations=transforms,targets=targets,gates=dict(source_inventory='PASS466',unique_ABI2='PASS466_each_target',fresh_Thor_link='PASS_466_plus_dispatch',probe_rebase='PASS_exact_guest_source_and_ELF_words',fresh_QEMU64='PASS64_NATIVE_EQUIVALENCE',whole_harness_QEMU='NOT_RUN',Thor_Normandy='NOT_RUN_GATE_OPEN',Switch_composition='E2_PENDING',console='NOT_READY'),limits=['Directed64-case QEMU equivalence only; not whole-corpus, ISA, performance, or console acceptance.','270 Switch objects recompiled;196 preserved only after exact new-source and object hash equivalence.','Original T2256 failing corpus and receipts retained unchanged.'])
assert read(O/'qemu64.json')['status']=='PASS_FRESH_QEMU64'
assert read(O/'inventory.json')['sites']==8300
manifest['saved_dispatch_metadata']=dict(path=str(O/'inventory.json'),sha256=sha(O/'inventory.json'),sites=8300,fixture_blocks=817)
manifest['prior_failure_preserved']=dict(path=str(R/'out/t2256-f3-complete/qemu-failure.json'),sha256=sha(R/'out/t2256-f3-complete/qemu-failure.json'))
manifest['fresh_Thor_ELF']=linked['binary']
save(O/'delivery-manifest.json',manifest)
print('INPUTS COMPLETE:466 each target;8300 sites equal;directed QEMU64 PASS;Normandy pending')
