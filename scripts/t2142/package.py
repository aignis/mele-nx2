"""Replace exactly seven F2 members and verify all other member bytes."""
import pathlib,json,hashlib,subprocess,shutil,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2142-f2';M=W/'metadata/tasks/T2142';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();dig=lambda b:hashlib.sha256(b).hexdigest();read=lambda p:json.loads(p.read_text())
def members(p):
 b=p.read_bytes();assert b[:8]==b'!<arch>\n';pos=8;names=b'';out={}
 while pos<len(b):
  h=b[pos:pos+60];size=int(h[48:58]);name=h[:16].decode().strip();data=b[pos+60:pos+60+size];pos+=60+size+(size&1)
  if name=='//':names=data;continue
  if name=='/':continue
  if name.startswith('/') and name[1:].isdigit():name=names[int(name[1:]):].split(b'/\n',1)[0].decode()
  else:name=name.rstrip('/')
  assert name not in out;out[name]=dig(data)
 return out
a=read(W/'metadata/tasks/T2141/receipt.json');recipe=read(O/'recipe.json');assert not subprocess.check_output(['git','--git-dir='+str(R/'.git'),'diff',a['integration_commit'],recipe['source_commit'],'--','renderer/base133'])
base=R/a['archive']['path'];assert sha(base)==a['archive']['sha256'];before=members(base);chosen={};evidence=[]
for x in a['existing_candidates']:
 if x['member'] not in a['closure']['replace_without_compilation']:continue
 assert x['usable'];p=R/x['path'];assert sha(p)==x['sha256'];rec=R/x['evidence']['receipt'];assert sha(rec)==x['evidence']['sha256'];chosen[x['member']]=p;evidence.append(dict(member=x['member'],kind='T2095_reused_recorded_dependencies',evidence=x))
for x in read(O/'objects.json')['objects']:
 p=pathlib.Path(x['path']);rec=pathlib.Path(x['receipt']);assert sha(p)==x['sha256'] and sha(rec)==x['receipt_sha256'];rr=read(rec);assert rr['compile_returncode']==0
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rr['sources']+rr['headers'])
 chosen[x['member']]=p;evidence.append(dict(member=x['member'],kind='T2142_compilation',evidence=x))
assert set(chosen)==set(a['closure']['stale_members']) and len(chosen)==7
out=O/'libvideocore-f2.a';shutil.copy2(base,out)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(out),*[str(p) for p in chosen.values()]],check=True)
after=members(out);assert list(after)==list(before) and len(after)==187
for n,h in after.items():assert h==(sha(chosen[n]) if n in chosen else before[n]),n
changed=[n for n in after if after[n]!=before[n]];assert set(changed)<=set(chosen)
r=dict(task='T2142',source_commit=recipe['source_commit'],compile_remote=recipe['compile_remote'],archive=dict(path=str(out.relative_to(R)),sha256=sha(out),members=187),base=a['archive'],counts=dict(replaced=4,recompiled=3,unchanged=180,unresolved_effective_provenance=46),selected_members=evidence,byte_changed_members=changed,members=[dict(member=n,sha256=h,previous_sha256=before[n],changed=n in chosen) for n,h in after.items()],unresolved=a['closure']['unresolved_provenance_or_effective_headers'],limits=['NO GLOBAL PASS: 46 existing provenance/effective-header gaps retained verbatim from T2141.','134 inherited members reusable by recorded Git dependencies only; no new global include-resolution claim.','Four T2095 replacements reused by hashes and recorded dependency equality; no tests repeated.','Three new objects use actual dependency discovery and generated compile receipts; external vendor/toolchain dependencies hashed in dependency files, no new upstream provenance claim.','No NRO, FTP, Linux E1 bank changes or full F2/#5112 claim.'],inputs={str(p.relative_to(R)):sha(p) for p in [W/'metadata/tasks/T2141/receipt.json',O/'recipe.json',O/'objects.json']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
shutil.copy2(O/'recipe.json',M/'recipe.json')
print(json.dumps(dict(archive=r['archive'],counts=r['counts'],changed=changed),indent=2))
