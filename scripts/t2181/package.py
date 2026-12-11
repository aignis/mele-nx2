"""Compose confirmed T2174 objects only after integration; never run its bank."""
import pathlib,json,hashlib,subprocess,sys,functools,shutil,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2181-f2';O.mkdir(exist_ok=True);M=W/'metadata/tasks/T2181';M.mkdir(parents=True,exist_ok=True)
assert len(sys.argv)==2,'Requires E3-confirmed final delivery commit'
final=sys.argv[1];G=['git','--git-dir='+str(R/'.git')];resolve=lambda ref:subprocess.check_output(G+['rev-parse',ref],text=True).strip();final=resolve(final);head=resolve('e2/t2181-f2-candidate')
assert subprocess.run(G+['merge-base','--is-ancestor',final,head]).returncode==0,'Final delivery must already be integrated'
remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/t2174-id-buckets'],text=True).strip();assert remote.split()[0]==final
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=read(W/'metadata/tasks/T2175/receipt.json');v=read(W/'metadata/t2174/verification.json');assert v['status']=='PASS_SCOPED_EQUIVALENCE_AND_SIX_SWITCH_CONSUMERS'
bank=v['banks'];assert bank['bank']['status']=='PASS' and bank['bank']['queries']==153660
rebuilt=read(O/'objects.json');recipe=read(O/'recipe.json');candidates=rebuilt['objects'];assert len(candidates)==6
assert {x['member'] for x in candidates}=={x['member'] for x in v['objects']}
closure=set(read(O/'closure.json')['affected_members']);assert closure=={x['member'] for x in candidates}
assert subprocess.run(G+['merge-base','--is-ancestor',recipe['source_commit'],head]).returncode==0
batch=subprocess.Popen(G+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
@functools.lru_cache(None)
def blob(gp):
 batch.stdin.write((head+':'+gp+'\n').encode());batch.stdin.flush();h=batch.stdout.readline().split();assert h[-1]!=b'missing';b=batch.stdout.read(int(h[-1]));assert batch.stdout.read(1)==b'\n';return hashlib.sha256(b).hexdigest()
evidence=[];chosen={};sirit_hash='885bb47329022a2b505cd4c50220aff11bffe38d3ffa63991e9f768ef10b06d2';sirit_consumers=[]
for x in candidates:
 p=pathlib.Path(x['path']);rec=pathlib.Path(x['receipt']);assert sha(p)==x['sha256'] and sha(rec)==x['receipt_sha256'];rr=read(rec);assert rr['compile_returncode']==0 and all(y['commit']==recipe['source_commit'] for y in rr['sources'])
 checks=[]
 for y in rr['sources']+rr['headers']:
  assert y['git_blob_sha256']==y['sha256_before']==y['sha256_after'];gp=y['git_path'];assert blob(gp)==y['sha256_after'],gp;checks.append(dict(git_path=gp,sha256=blob(gp)))
 
 if any(y['git_path']=='renderer/base133/base/sirit/sirit.h' for y in rr['headers']):
  assert all(y['sha256_after']==sirit_hash for y in rr['headers'] if y['git_path']=='renderer/base133/base/sirit/sirit.h');sirit_consumers.append(x['member'])
 chosen[x['member']]=p;evidence.append(dict(object=x,integrated_inputs=checks))
batch.stdin.close();batch.wait()
s=(W/'scripts/t2142/package.py').read_text();ns={'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index("a=read(W/")],ns);members=ns['members']
old=R/base['archive']['path'];assert sha(old)==base['archive']['sha256'];before=members(old);assert before=={x['member']:x['sha256'] for x in base['members']}
out=O/'libvideocore-f2.a';shutil.copy2(old,out);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(out),*[str(p) for p in chosen.values()]],check=True);after=members(out);assert list(after)==list(before) and len(after)==187
for n,h in after.items():assert h==(sha(chosen[n]) if n in chosen else before[n])
r=dict(task='T2181',integration_commit=head,final_delivery_commit=final,verified_remote=remote,base_archive=base['archive'],archive=dict(path=str(out.relative_to(R)),sha256=sha(out),members=187),replaced=evidence,consumer_closure=sorted(closure),sirit_contract=dict(prior='metadata/tasks/T2167/receipt.json',header_sha256=sirit_hash,rebuilt_consumers=sirit_consumers,producers='unchanged and preserved by member hash'),unaffected_members=181,members=[dict(member=n,sha256=h,previous_sha256=before[n],replaced=n in chosen) for n,h in after.items()],reused_banks=bank,closure_evidence=read(O/'closure.json'),configuration=read(W/'metadata/t2169/verification.json')['configuration'],candidate_only=True,inputs={str(p.relative_to(R)):sha(p) for p in [W/'metadata/tasks/T2175/receipt.json',W/'metadata/t2174/verification.json',O/'objects.json',O/'recipe.json',O/'closure.json']},limits=['No repeated bank; final T2174 bank evidence reused. Six consumers rebuilt from integrated sources with generated receipts.','No NRO/FTP or global functional approval; candidate only, no accepted optimization without comparable measurement.','Inherited dependency/provenance limits remain in T2147/T2175 receipts.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(archive=r['archive'],replaced=len(chosen),preserved=181),indent=2))

shutil.copy2(O/'recipe.json',M/'recipe.json')
