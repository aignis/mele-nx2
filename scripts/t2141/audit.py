import pathlib,json,subprocess,hashlib,functools,collections,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2141-coherence';O.mkdir(exist_ok=True);M=W/'metadata/tasks/T2141';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();dig=lambda b:hashlib.sha256(b).hexdigest();read=lambda p:json.loads(p.read_text());G=['git','--git-dir='+str(R/'.git')];HEAD=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip()
batch=subprocess.Popen(G+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
@functools.lru_cache(None)
def blob(path):
 batch.stdin.write((HEAD+':'+path+'\n').encode());batch.stdin.flush();h=batch.stdout.readline().split()
 if h[-1]==b'missing':return None
 data=batch.stdout.read(int(h[-1]));assert batch.stdout.read(1)==b'\n';return data
pkg=read(W/'metadata/t2098/package.json');A=pathlib.Path(pkg['library']['path']);assert sha(A)==pkg['library']['sha256']
# Parse archive once; no objects extracted or compiled.
b=A.read_bytes();assert b[:8]==b'!<arch>\n';pos=8;names=b'';members={}
while pos<len(b):
 h=b[pos:pos+60];size=int(h[48:58]);name=h[:16].decode().strip();data=b[pos+60:pos+60+size];pos+=60+size+(size&1)
 if name=='//':names=data;continue
 if name=='/':continue
 if name.startswith('/') and name[1:].isdigit():name=names[int(name[1:]):].split(b'/\n',1)[0].decode()
 else:name=name.rstrip('/')
 assert name not in members;members[name]=dig(data)
assert len(members)==187
for r in pkg['library']['members']:assert members[r['member']]==r['sha256']
old=R/'out/t1958-rebuild';units={r['member']:r for r in read(old/'final-unit-results.json')['units'] if r['group']=='renderer'};inputs={r['path']:r for r in read(old/'final-inputs.json')['inputs']}
receipts=collections.defaultdict(list)
for task in ['t2068-f2','t2098-f2','t2095-fetch-parser']:
 for p in (R/'out'/task).glob('*.receipt.json'):
  r=read(p)
  if r.get('compile_returncode')==0:receipts[r['object']['sha256']].append((p,r))
@functools.lru_cache(None)
def compare_record(path,expected):
 data=blob(path);return None if data is None else dig(data)==expected

def assess_receipt(p,r):
 changes=[];gaps=[]
 for x in r['sources']+r['headers']:
  if x.get('origin')=='git' or x.get('git_path'):
   gp=x.get('git_path');expected=x.get('sha256_after');good=compare_record(gp,expected)
   if good is False:changes.append(gp)
   elif good is None:gaps.append(gp)
   if x.get('git_blob_sha256')!=x.get('sha256_before') or x.get('sha256_before')!=expected:gaps.append('source/blob mismatch:'+str(gp))
  else:
   # Non-project toolchain/vendor provenance remains separately scoped.
   pass
 return dict(receipt=str(p.relative_to(R)),sha256=sha(p),changed_inputs=sorted(set(changes)),missing_inputs=sorted(set(gaps)),scope='Recorded Git dependencies only; does not rediscover compiler include resolution')
rows=[]
for name,h in members.items():
 row=dict(member=name,sha256=h);rs=receipts.get(h,[])
 if rs:
  r=assess_receipt(*rs[-1]);row.update(producer='generated_compile_receipt',evidence=r,classification='STALE_RECORDED_INPUTS' if r['changed_inputs'] else 'UNACCREDITED_INPUTS' if r['missing_inputs'] else 'REUSABLE_RECORDED_GIT_INPUTS')
 else:
  u=units.get(name);changes=[];gaps=[];legacy=[]
  binding=bool(u and u.get('approved_for_object_correspondence') and h in [u.get('reference_actual_sha256'),u.get('reference_expected_sha256'),u.get('candidate_sha256')])
  if binding:
   for dep in u.get('compiler_dependency_paths',[]):
    x=inputs.get(dep)
    if not x:gaps.append(dep);continue
    gp=x.get('git_path')
    if not gp and '/renderer/base133/' in dep:gp='renderer/base133/'+dep.split('/renderer/base133/',1)[1]
    if gp:
     good=compare_record(gp,x['sha256_before'])
     if good is False:changes.append(gp)
     elif good is None:gaps.append(dep)
    elif '/out/t72/library/tree/' in dep:
     suffix=dep.split('/out/t72/library/tree/',1)[1];candidates=[]
     for root in ['renderer/base133/layers/'+v for v in ['01','02','03','05','06','08','09','13']]+['renderer/base133/base']:
      data=blob(root+'/'+suffix)
      if data is not None:candidates.append({'path':root+'/'+suffix,'sha256':dig(data),'matches_recorded':dig(data)==x['sha256_before']})
     legacy.append({'recorded_path':dep,'recorded_sha256':x['sha256_before'],'current_candidates':candidates})
     # Legacy tree resolution cannot be inferred solely from another unit's -I order.
     gaps.append('legacy include resolution:'+suffix)
  else:gaps.append('No matching accredited T1958 correspondence or generated receipt')
  row.update(producer='T1958_correspondence' if binding else 'HASH_ONLY',classification='STALE_RECORDED_INPUTS' if changes else 'UNACCREDITED_EFFECTIVE_HEADERS' if gaps else 'REUSABLE_RECORDED_GIT_INPUTS',evidence={'binding':binding,'changed_inputs':sorted(set(changes)),'missing_inputs':sorted(set(gaps)),'legacy_header_candidates':legacy,'status':u.get('status') if u else None})
 rows.append(row)
# Existing T2095 candidates can close some known stale members without compiling.
candidates=[]
for x in read(W/'metadata/t2095/compose-recipe.json')['objects']:
 p=R/x['path'];assert sha(p)==x['sha256'];rs=receipts[x['sha256']];check=assess_receipt(*rs[-1]);candidates.append(dict(member=x['member'],path=x['path'],sha256=x['sha256'],already_in_archive=members.get(x['member'])==x['sha256'],usable=not check['changed_inputs'] and not check['missing_inputs'],evidence=check))
stale=[r['member'] for r in rows if r['classification']=='STALE_RECORDED_INPUTS'];replacement=[x['member'] for x in candidates if x['usable'] and not x['already_in_archive'] and x['member'] in stale];unresolved=[r['member'] for r in rows if r['classification'].startswith('UNACCREDITED') and r['member'] not in replacement]
d=dict(task='T2141',integration_commit=HEAD,archive={'path':str(A.relative_to(R)),'sha256':sha(A),'members':187},counts=dict(collections.Counter(r['classification'] for r in rows)),members=rows,existing_candidates=candidates,closure={'stale_members':stale,'replace_without_compilation':replacement,'minimum_demonstrated_recompile':[x for x in stale if x not in replacement],'unresolved_provenance_or_effective_headers':unresolved,'instruction':'First substitute accredited T2095 candidates, then rebuild demonstrated stale remainder from one coherent staged source/include tree. Resolve unknown dependency/include provenance before claiming complete closure; unknowns are not proven ABI failures.'},inputs={str(p.relative_to(R)):sha(p) for p in [W/'metadata/t2098/package.json',old/'final-unit-results.json',old/'final-inputs.json']},limits=['No global coherence PASS: recorded dependency equality does not prove absence of shadowing from unrecorded new include paths.','STALE_RECORDED_INPUTS means bytes changed, not demonstrated ABI incompatibility or a Switch crash.','Linux T2127/T2136 duplicate-header failure is a risk reference only; not reproduced on Switch.','No tests, compilation, NRO, FTP or modifications to E1 bank.','#5112 and F2 conjunto remain incomplete.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(d,indent=2)+'\n')
batch.stdin.close();batch.wait();print(json.dumps({'counts':d['counts'],'closure':d['closure']},indent=2))
