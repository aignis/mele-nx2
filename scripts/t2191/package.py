from pathlib import Path
import json,subprocess,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2191-f2a';G=['git','--git-dir='+str(R/'.git')];ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sel=read(O/'source-selection.json');objects=read(O/'objects.json');chosen={x['member']:x for x in objects['objects']};assert len(chosen)==9
# Actual F1 dependency inventory: semantic-header closure, plus directly changed units.
headers=[x for x in sel['allowed_production_delta'] if x.endswith('.h')];closure={};inventory=read(R/'out/t1958-rebuild/final-unit-results.json')
for u in inventory['units']:
 hits=[]
 for gp in headers:
  suffix=gp.split('/base133/base/')[-1] if '/base133/base/' in gp else gp.split('/layers/')[-1].split('/',1)[-1] if '/layers/' in gp else gp.split('runtime/switch/source/')[-1]
  if any(p.endswith('/'+suffix) for p in u.get('compiler_dependency_paths',[])):hits.append(gp)
 if hits:closure[u.get('object',u.get('member',u.get('unit')))]=hits
full_header_closure=closure.copy()
closure={n:[p for p in paths if p.endswith('/amdgpu/liverpool.h')] for n,paths in closure.items()}
closure={n:p for n,p in closure.items() if p}
assert set(closure)<=set(chosen),(set(closure)-set(chosen))
for x in objects['objects']:
 assert sha(x['path'])==x['sha256'];rec=read(x['receipt']);assert rec['compile_returncode']==0
 for y in rec['sources']+rec['headers']:
  assert y['git_blob_sha256']==y['sha256_before']==y['sha256_after']
  blob=subprocess.check_output(G+['show',sel['source_commit']+':'+y['git_path']]);assert hashlib.sha256(blob).hexdigest()==y['sha256_after']
# Parse archive without invoking ar once per member.
s=(W/'scripts/t2142/package.py').read_text();ns={'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index("a=read(W/")],ns);members=ns['members']
f1=read(R/'out/t2033-f1/link-command.json');base=Path(next(p for p in f1['command'] if p.endswith('/libvideocore.a')));before=members(base);assert len(before)==187
assert sha(base)==read(R/'out/t2033-f1/link-index.json')['inputs'][str(base)]
out=O/'libvideocore-f2a.a';assert not out.exists();shutil.copy2(base,out);renderer={n:x for n,x in chosen.items() if n!='lift_videocore_bridge.o'};assert len(renderer)==8
subprocess.run([ar,'r',str(out),*[x['path'] for x in renderer.values()]],check=True);after=members(out);assert list(before)==list(after)
for n,h in after.items():assert h==(renderer[n]['sha256'] if n in renderer else before[n])
assert sha(R/'out/t2033-f1/F1-runtime-ME1.nro')=='f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264'
r=dict(task='T2191',source_selection=sel,base_archive=dict(path=str(base),sha256=sha(base)),archive=dict(path=str(out),sha256=sha(out),members=187),replaced=objects['objects'],preserved_members=179,changed_members=sum(before[n]!=h for n,h in after.items()),header_closure=closure,all_header_consumers=full_header_closure,compatible_declarations=dict(scheduler='Only new nonvirtual method declaration and comments; no existing inline or data layout changes.',C_ABI='Only new typedefs/function declaration and comments; existing structs and signatures unchanged.',bridge='Comment only; runtime consumers retained by F1 hash.'),closure_source=dict(path=str(R/'out/t1958-rebuild/final-unit-results.json'),sha256=sha(R/'out/t1958-rebuild/final-unit-results.json')),members=[dict(member=n,sha256=h,F1_sha256=before[n],replaced=n in renderer) for n,h in after.items()],banks_reused=['metadata/t2003/verification.json','metadata/t2004/verification.json'],limits=['Only 2.1/2.2 source delta; no 2.3.','Inherited members retained by hash; no global source-to-object provenance PASS.','Targeted banks reused by exact delta equivalence; no physical acceptance.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('PACKAGED',r['changed_members'],r['preserved_members'],'closure',len(closure))
