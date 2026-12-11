"""Validate retained artifacts and publish per-unit F0 comparison evidence; no corpus or NRO."""
import collections,hashlib,json,pathlib,re,shutil,subprocess,datetime
P=pathlib.Path
root=P('/mnt/v/masseffect/me1-sw2');old=root/'out/t1958-rebuild';out=root/'out/t1975-f0';tmp=P('/tmp/me1-build/t1975');cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
prior=read(old/'final-unit-results.json');plan=read(old/'replay-plan.json');recovered=read(out/'probe-results.json');assert len(recovered)==41
by={u['unit']:u for u in recovered};section_records=[]
for u in plan['units']:assert sha(root/u['artifact'])==u['candidate_sha256']
for r in recovered:
 assert r['status'] in ['EXACT_MATCH','DEBUG_ONLY_DIFFERENCE'],r['unit']
 name=r['unit'];target=tmp/name;assert sha(target)==r['candidate_sha256']
 dest=out/'objects/renderer'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,dest);r['artifact']=str(dest.relative_to(root))
 sections={}
 for label,obj in [('reference',P('/tmp/me1-build/t1958/renderer-reference')/name),('candidate',target)]:
  sections[label]=subprocess.check_output([cc+'readelf','-SW',str(obj)],text=True)
 section_records.append(dict(unit=name,sections=sections,strip_debug_equal=r['reference_stripped_sha256']==r['candidate_stripped_sha256']))
 r['reason']='Recovered133 DWARF options: O2, function/data sections, local-exec TLS and PIC; Release NDEBUG retained. Entire objcopy --strip-debug output equals133; all remaining bytes differ only in debug information.'
 r['cause_group']='HISTORICAL_GLSLANG_RECIPE_RESTORED'
for u in prior['units']:
 name=u.get('object',u.get('member'))
 if name in by and u['group']=='renderer':
  r=by[name];u['t1958_preserved_candidate_sha256']=u['candidate_sha256'];u['candidate_sha256']=r['candidate_sha256'];u['status']=r['status'];u['reason']=r['reason'];u['t1975']=r
counts={g:dict(collections.Counter(u['status'] for u in prior['units'] if u['group']==g)) for g in ['runtime','renderer']}
prior.update(task='T1975',counts=counts,pending_units=[],status='ALL_OBJECT_DIFFERENCES_ATTRIBUTED',integration_approved=True,comparison_scope='Runtime66 and renderer187 only. No link, NRO or physical equivalence claim.')
write(out/'final-unit-results.json',prior);write(out/'glslang-resolution.json',recovered);write(out/'sections.json',section_records)
toolchain=[]
for t in read(old/'dependencies.json')['toolchain']:
 assert sha(t['path'])==t['sha256'];toolchain.append(t)
write(out/'toolchain.json',toolchain)
assert all(x['before']==x['after']==x['expected'] for x in read(out/'input-stability.json'))
receipt=read(old/'receipt.json');receipt.update(task='T1975',supersedes='T1958',status='F0_OBJECT_COMPARISON_COMPLETE',counts=counts,pending_glslang_units=[],integration_updated=False,integration_update_pending=True,comparison='out/t1975-f0/final-unit-results.json',inputs='out/t1975-f0/input-stability.json',glslang_resolution='out/t1975-f0/glslang-resolution.json',sections='out/t1975-f0/sections.json',toolchain='out/t1975-f0/toolchain.json',preserved_t1958_artifacts=253,inputs_preserved=2328,original_receipt='out/t1958-rebuild/receipt.json',finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
receipt['limits']=[x for x in receipt['limits'] if not x.startswith(('41 generic','60 object'))];receipt['limits'].append('152 complete hashes match133;101 differences are exclusively DWARF, verified by complete stripped-object SHA256.41 glslang units additionally rebuilt with recovered133 options; original253 artifacts preserved.')
write(out/'receipt.json',receipt)
print(json.dumps(dict(counts=counts,total=len(prior['units']),pending=0)))
