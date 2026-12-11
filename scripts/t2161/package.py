"""Compose confirmed T2154 objects only after integration; never run its bank."""
import pathlib,json,hashlib,subprocess,sys,functools,shutil,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2161-f2';O.mkdir(exist_ok=True);M=W/'metadata/tasks/T2161';M.mkdir(parents=True,exist_ok=True)
assert len(sys.argv)==2,'Requires E3-confirmed final delivery commit'
final=sys.argv[1];G=['git','--git-dir='+str(R/'.git')];resolve=lambda ref:subprocess.check_output(G+['rev-parse',ref],text=True).strip();final=resolve(final);head=resolve('e2/t2161-f2-buckets')
assert subprocess.run(G+['merge-base','--is-ancestor',final,head]).returncode==0,'Final delivery must already be integrated'
remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/t2154-bucket-entry-final'],text=True).strip();assert remote.split()[0]==final
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=read(W/'metadata/tasks/T2152/receipt.json');v=read(W/'metadata/t2154/verification.json');assert v['status']=='PASS_TARGETED_DIFFERENTIAL_REGISTRATION_AND_SWITCH';assert subprocess.run(G+['merge-base','--is-ancestor',v['remote'],final]).returncode==0
bank=v['banks'];assert all(x['status']=='PASS' for x in bank.values()) and bank['bank']['queries']==153660
rebuilt=read(O/'objects.json');recipe=read(O/'recipe.json');candidates=rebuilt['objects'];assert len(candidates)==6
assert {x['member'] for x in candidates}=={x['member'] for x in v['objects']}
assert subprocess.run(G+['merge-base','--is-ancestor',recipe['source_commit'],head]).returncode==0
rows=read(R/'out/t1958-rebuild/final-unit-results.json')['units'];closure={x['member'] for x in rows if x['group']=='renderer' and any(d.endswith('/video_core/texture_cache/texture_cache.h') for d in x['compiler_dependency_paths'])};assert closure=={x['member'] for x in candidates}
# Confirm actual current generated receipts do not add another consumer.
hashes={x['sha256']:x['member'] for x in base['members']};observed=set()
for task in ['t2068-f2','t2098-f2','t2095-fetch-parser','t2142-f2','t2147-f2','t2152-f2']:
 for p in (R/'out'/task).glob('*.receipt.json'):
  x=read(p);h=x.get('object',{}).get('sha256')
  if h in hashes and any(y.get('git_path','').endswith('/texture_cache/texture_cache.h') for y in x['sources']+x['headers']):observed.add(hashes[h])
assert observed==closure
batch=subprocess.Popen(G+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
@functools.lru_cache(None)
def blob(gp):
 batch.stdin.write((head+':'+gp+'\n').encode());batch.stdin.flush();h=batch.stdout.readline().split();assert h[-1]!=b'missing';b=batch.stdout.read(int(h[-1]));assert batch.stdout.read(1)==b'\n';return hashlib.sha256(b).hexdigest()
evidence=[];chosen={}
for x in candidates:
 p=pathlib.Path(x['path']);rec=pathlib.Path(x['receipt']);assert sha(p)==x['sha256'] and sha(rec)==x['receipt_sha256'];rr=read(rec);assert rr['compile_returncode']==0 and all(y['commit']==recipe['source_commit'] for y in rr['sources'])
 checks=[]
 for y in rr['sources']+rr['headers']:
  assert y['git_blob_sha256']==y['sha256_before']==y['sha256_after'];gp=y['git_path'];assert blob(gp)==y['sha256_after'],gp;checks.append(dict(git_path=gp,sha256=blob(gp)))
 chosen[x['member']]=p;evidence.append(dict(object=x,integrated_inputs=checks))
batch.stdin.close();batch.wait()
s=(W/'scripts/t2142/package.py').read_text();ns={'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index("a=read(W/")],ns);members=ns['members']
old=R/base['archive']['path'];assert sha(old)==base['archive']['sha256'];before=members(old);assert before=={x['member']:x['sha256'] for x in base['members']}
out=O/'libvideocore-f2.a';shutil.copy2(old,out);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(out),*[str(p) for p in chosen.values()]],check=True);after=members(out);assert list(after)==list(before) and len(after)==187
for n,h in after.items():assert h==(sha(chosen[n]) if n in chosen else before[n])
r=dict(task='T2161',integration_commit=head,final_delivery_commit=final,verified_remote=remote,base_archive=base['archive'],archive=dict(path=str(out.relative_to(R)),sha256=sha(out),members=187),replaced=evidence,consumer_closure=sorted(closure),unaffected_members=181,members=[dict(member=n,sha256=h,previous_sha256=before[n],replaced=n in chosen) for n,h in after.items()],reused_banks=bank,closure_evidence=read(O/'closure.json'),inputs={str(p.relative_to(R)):sha(p) for p in [W/'metadata/tasks/T2152/receipt.json',W/'metadata/t2154/verification.json',O/'objects.json',O/'recipe.json',O/'closure.json']},limits=['No repeated bank; final T2154 bank evidence reused. Six consumers rebuilt from integrated sources with generated receipts.','No NRO/FTP or global functional approval; partial #5219 only.','Inherited dependency/provenance limits remain in T2147/T2152 receipts.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(archive=r['archive'],replaced=len(chosen),preserved=181),indent=2))

shutil.copy2(O/'recipe.json',M/'recipe.json')
