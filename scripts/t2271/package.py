"""Assemble complete187 archive: four clean binding consumers,183 exact F2 members."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2271-bindings'
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=(W/'scripts/t2142/package.py').read_text();ns={'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index('a=read(W/')],ns);members=ns['members']
r=read(O/'recipe.json');objs=read(O/'objects.json')['objects'];e3=read(W/'metadata/t2263/verification.json');assert len(objs)==4 and {x['member'] for x in objs}==set(e3['affected_members'])
G=['git','--git-dir='+str(R/'.git')]
assert set(subprocess.check_output(G+['diff','--name-only',r['baseline'],r['source_commit'],'--','renderer'],text=True).splitlines())==set(r['changed_paths'])
base=R/'out/t2181-f2/libvideocore-f2.a';expected=read(W/'metadata/tasks/T2190/recipe.json')['reference_artifacts']['out/t2181-f2/libvideocore-f2.a']['sha256'];assert sha(base)==expected;a=members(base);chosen={}
for x in objs:
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256'];rec=read(x['receipt']);assert rec['compile_returncode']==0 and '-DT2217_TRACE=0' in rec['command']
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rec['sources']+rec['headers'])
 assert not any(y['git_path'].endswith('/t2217_trace.h') for y in rec['headers'])
 chosen[x['member']]=x['path']
out=O/'libvideocore-f2-bindings.a'
if not out.exists():
 shutil.copy2(base,out);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(out),*chosen.values()],check=True)
b=members(out);assert list(a)==list(b) and len(b)==187
for n,h in b.items():assert h==(sha(chosen[n]) if n in chosen else a[n])
p=dict(task='T2271',status='PASS_CLEAN_F2_BINDINGS_ARCHIVE_ONLY',source_commit=r['source_commit'],source_snapshot_ref='entrega/2271-f2-source',integration_commit=r['integration_commit'],baseline=r['baseline'],archive=dict(path=str(out.relative_to(R)),sha256=sha(out),members=187),replaced=objs,preserved_members=183,members=[dict(member=n,sha256=h,previous_sha256=a[n],rebuilt=n in chosen) for n,h in b.items()],source_delta_paths=r['changed_paths'],reused_E3_equivalence=e3['quick_test'],E3_archive_not_selected=e3['archive'],limits=['E3 bank reused by exact bindings source hash; four consumers recompiled to remove inherited trace sources.','No complete#5219 or physical correctness/performance claim.','Historical corpus/global provenance gaps remain.'])
p['E3_source_encodings']=[]
for gp,h in e3['sources'].items():
 blob=subprocess.check_output(G+['show',r['source_commit']+':'+gp]);assert blob==subprocess.check_output(G+['show','40022f94:'+gp]);lf=hashlib.sha256(blob).hexdigest();crlf=hashlib.sha256(blob.replace(b'\n',b'\r\n')).hexdigest();assert h in [lf,crlf];p['E3_source_encodings'].append(dict(path=gp,compiled_Git_LF_sha256=lf,E3_receipt_sha256=h,only_EOL_difference=h!=lf))
(O/'archive-receipt.json').write_text(json.dumps(p,indent=2)+'\n');print('ARCHIVE_PASS4_REBUILT183_PRESERVED',p['archive'])
