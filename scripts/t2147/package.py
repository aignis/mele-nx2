"""Compose the two corrected legacy members, retaining every other archive member."""
import pathlib,json,hashlib,subprocess,shutil,datetime,functools
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2147-f2';M=W/'metadata/tasks/T2147';M.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# Reuse the archive parser only, without executing the prior packaging task.
s=(W/'scripts/t2142/package.py').read_text();ns={'hashlib':hashlib,'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index("a=read(W/")],ns);members=ns['members']
base=read(W/'metadata/tasks/T2142/receipt.json');audit=read(O/'dependency-audit.json');recipe=read(O/'recipe.json');source=recipe['source_commit'];assert source.startswith('84d4b912');assert len(audit['members'])==46 and not audit['gaps']
# Bind every effective project dependency to the declared integration blob.
batch=subprocess.Popen(['git','--git-dir='+str(R/'.git'),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
@functools.lru_cache(None)
def blob(gp):
 batch.stdin.write((source+':'+gp+'\n').encode());batch.stdin.flush();h=batch.stdout.readline().split();assert h[-1]!=b'missing',gp;b=batch.stdout.read(int(h[-1]));assert batch.stdout.read(1)==b'\n';return hashlib.sha256(b).hexdigest()
identity=[]
for row in audit['members']:
 for d in row['dependencies']:
  path=d.get('effective_path',d.get('path'));p=pathlib.Path(path)
  if p.is_relative_to(O/'source'):
   gp=p.relative_to(O/'source').as_posix().replace('header-overlay/','renderer/base133/base/');h=sha(p);assert h==blob(gp);identity.append(dict(member=row['member'],path=path,git_path=gp,sha256=h,blob_sha256=blob(gp)))
batch.stdin.close();batch.wait()
old=R/base['archive']['path'];assert sha(old)==base['archive']['sha256'];before=members(old);assert before=={x['member']:x['sha256'] for x in base['members']};chosen={};new=read(O/'objects.json')
for x in new['objects']:
 p=pathlib.Path(x['path']);rec=pathlib.Path(x['receipt']);assert sha(p)==x['sha256'] and sha(rec)==x['receipt_sha256'];rr=read(rec);assert rr['compile_returncode']==0 and all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rr['sources']+rr['headers']);chosen[x['member']]=p
assert set(chosen)==set(audit['recompile']) and len(chosen)==2
out=O/'libvideocore-f2.a';shutil.copy2(old,out);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(out),*[str(p) for p in chosen.values()]],check=True);after=members(out);assert list(after)==list(before)
for n,h in after.items():assert h==(sha(chosen[n]) if n in chosen else before[n])
for r in audit['members']:
 if r['member'] in chosen:r['status']='RECOMPILED_EFFECTIVE_INPUTS';r['new_sha256']=after[r['member']]
# Extend the existing scoped receipt; retain old correspondences and original 46-item history.
r=base.copy();r.update(task='T2147',source_commit=source,compile_remote=recipe['compile_remote'],parent_receipt='metadata/tasks/T2142/receipt.json',base_archive=base['archive'],archive=dict(path=str(out.relative_to(R)),sha256=sha(out),members=len(after)),counts=dict(legacy_members_closed=46,reused=44,recompiled=2,remaining_of_46=0,other_members_preserved=185,byte_changed=sum(before[n]!=after[n] for n in after)),unresolved=[],previous_unresolved=base['unresolved'],dependency_closure=audit,project_blob_identity=identity,recompiled_objects=new,members=[dict(member=n,sha256=h,previous_sha256=before[n],selected_new=n in chosen) for n,h in after.items()],limits=['All 46 T2141 unknown members closed against recovered effective dependency records; two stale scheduler consumers rebuilt.','Coherence scope: inherited134 remains recorded-Git-dependency equivalence from T2141; no new global include-rediscovery claim for these members.','Not a global F2 functional, ABI, runtime or #5112 PASS; no NRO/FTP or changes to E1 bank.','41 glslang members bound to T1975 actual candidate bytes and stable effective dependency inputs, retaining strip-debug correspondence to133.','Unrecorded include shadowing elsewhere is outside this targeted46 closure.'],notes=['T2143 recipe file/commit was unavailable in local branches/out; recovered the stated41 T1975 + five T1958 correspondences directly from preserved evidence.'],inputs={str(p.relative_to(R)):sha(p) for p in [W/'metadata/tasks/T2142/receipt.json',O/'dependency-audit.json',O/'objects.json',R/'out/t1975-f0/final-unit-results.json',R/'out/t1975-f0/input-stability.json',R/'out/t1958-rebuild/final-unit-results.json',R/'out/t1958-rebuild/final-inputs.json',R/'out/t1958-rebuild/replay-plan.json']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
shutil.copy2(O/'recipe.json',M/'recipe.json');print(json.dumps(dict(archive=r['archive'],counts=r['counts'],scheduler=[(x['member'],x['scheduler']) for x in audit['members'] if x.get('scheduler')]),indent=2))
