"""Read-only historic Thor runtime provenance audit; no compile/link/device commands."""
from pathlib import Path
import json,hashlib,subprocess,collections
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2389';O.mkdir(exist_ok=True)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
runtime=read(W/'metadata/tasks/T2385/verification.json')['runtime'];af={x['path']:x['sha256'] for x in read(R/'out/t2328-af-variant/thor-manifest.json')['retained_inputs']}
roots={Path(p).parent if Path(p).parent.name not in ('objects','linux-objects','corrected','diagnostic','casefold','aarch64-linux') else Path(p).parent.parent for p in runtime}
index=collections.defaultdict(list);cache={};evidence=[]
for root in sorted(roots):
 for p in root.rglob('*.json'):
  if p.stat().st_size>5000000:continue
  try:r=read(p)
  except (ValueError,UnicodeError):continue
  if isinstance(r,dict) and r.get('producer_kind')=='compile_wrapper':index[r['object']['sha256']].append((p,r))
def validate(p,r):
 issues=[];d=r.copy();stored=d.pop('receipt_digest_sha256',None)
 if digest(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())!=stored:issues.append('receipt_digest')
 if r['compile_returncode']!=0:issues.append('compile_returncode')
 if not r['sources']:issues.append('no_sources')
 for x in r['sources']+r['headers']:
  key=(x.get('commit'),x.get('git_path'))
  if key not in cache:
   v=subprocess.run(['git','--git-dir',str(R/'.git'),'show',str(key[0])+':'+str(key[1])],capture_output=True);cache[key]=digest(v.stdout) if v.returncode==0 else None
  if not (cache[key]==x.get('git_blob_sha256')==x['sha256_before']==x['sha256_after']):issues.append('blob_or_stability:'+str(key))
 headers={x['local_path'] for x in r['headers']}
 if not set(r.get('depfile',{}).get('headers_discovered',[]))<=headers:issues.append('depfile_coverage')
 if not r.get('command') or not r.get('toolchain',{}).get('compiler_sha256'):issues.append('configuration_missing')
 return dict(uncovered_headers=sorted(set(r.get('depfile',{}).get('headers_discovered',[]))-headers),path=str(p),sha256=sha(p),issues=issues,command=r['command'],sources=r['sources'],headers=r['headers'],toolchain=r['toolchain'])
rows=[]
for p,h in runtime.items():
 assert sha(p)==h and af[p]==h,p
 receipts=[validate(q,r) for q,r in index[h]]
 rows.append(dict(path=p,sha256=h,F3_AF_exact=True,status='ACCREDITED_COMPILE_RECEIPT' if any(not x['issues'] for x in receipts) else 'GAP',receipts=receipts))
# A relocatable main is accredited only if all three selected component receipts validate.
composition=read(R/'out/t2048-thor-f1/main-composition.json')
main=next(x for x in rows if x['path']==composition['output'])
assert main['sha256']==composition['sha256']
components=[]
for path,h in composition['inputs'].items():
 assert sha(path)==h
 checks=[validate(p,r) for p,r in index[h]]
 components.append(dict(path=path,sha256=h,receipts=checks,passed=any(not r['issues'] for r in checks)))
main['composition']=dict(path=str(R/'out/t2048-thor-f1/main-composition.json'),sha256=sha(R/'out/t2048-thor-f1/main-composition.json'),command=composition['command'],components=components)
if all(x['passed'] for x in components):main['status']='ACCREDITED_COMPONENT_RECEIPTS'
# Savedata has a useful legacy source/configuration receipt, but lacks per-compile depfiles/digests.
lib=next(x for x in rows if x['path'].endswith('libthor_savedata.a'))
legacy=read(R/'out/t1936-thor-savedata/receipt.json');prov=read(R/'out/t1936-thor-savedata/source-provenance.json')
assert legacy['artifacts']['aarch64-linux/libthor_savedata.a']==lib['sha256']
for entry in prov['sources']:
 b=subprocess.check_output(['git','--git-dir',str(R/'.git'),'show',prov['source_tree']+':'+entry['path']]);assert digest(b)==entry['sha256']
for name,h in legacy['artifacts'].items():
 if name.startswith('aarch64-linux/'):assert sha(R/'out/t1936-thor-savedata'/name)==h
lib['legacy_evidence']=dict(source_tree=prov['source_tree'],source_blob_hashes_checked=len(prov['sources']),receipt_sha256=sha(R/'out/t1936-thor-savedata/receipt.json'),source_configuration='ACCREDITED_LEGACY',gap='No compile-wrapper depfile/header coverage or toolchain digest')
rebuild=[]
for x in rows:
 if x['status']!='GAP':continue
 commands=[];reason=''
 if x['receipts']:
  r=x['receipts'][0];commands=[r['command']];reason='Recorded compiler flags; restore recorded source blobs, freeze uncovered headers, redirect -o/-MF to /tmp/me1-build/t2389. New receipt required; historical missing header bytes cannot be proved retrospectively.'
 elif x is lib:
  commands=[c['command'] for c in legacy['commands'] if c['name'].startswith('aarch64-linux-') and ('-c' in c['command'] or 'rcs' in c['command'])];reason='Freeze source tree '+prov['source_tree']+'; redirect outputs to /tmp/me1-build/t2389; wrap each of three compilations with receipts and hash archive members.'
 elif x is main:
  commands=[r['command'] for c in components for r in c['receipts'] if r['issues']];reason='Only rebuild uncovered component(s), then recorded gcc -r composition; keep all other components.'
 else:
  n=Path(x['path']).stem
  if n=='nro_filelist':src=R/'runtime/switch/source/nro_filelist.S'
  elif n=='shims_gen':src=R/'out/lift-gen/shims_gen.c'
  elif n=='import_map':src=R/'out/codex-imports/final/import_map.c'
  else:src=R/'out/pd3-gen'/(n+'.c')
  assert src.exists(),src
  commands=[['aarch64-linux-gnu-gcc','-O2','-g','-fshort-wchar','-DME1_HOST_BENCH','-I'+str(R/'out/pd3-gen'),'-I'+str(R/'out/codex-imports/final'),'-c',str(src),'-o','/tmp/me1-build/t2389/'+n+'.o','-MMD','-MF','/tmp/me1-build/t2389/'+n+'.d']]
  reason='Minimal coherent Linux rebuild, NOT recovered original flags or proven same object. Freeze/hash generated source and includes first; use compile_with_receipt. Filelist additionally needs historical filelist.txt and its incbin path.'
  x['rebuild_source']=dict(path=str(src),sha256=sha(src))
 # Planning only: never emit commands that overwrite any candidate object.
 materialize=[];redirects={}
 for r in x['receipts']:
  for z in r['sources']+r['headers']:
   staged='/tmp/me1-build/t2389/frozen'+z['local_path']
   redirects[z['local_path']]=staged
   materialize.append(dict(destination=staged,commit=z['commit'],git_path=z['git_path'],sha256=z['sha256_after']))
 safe=[]
 for cmd in commands:
  cmd=[redirects.get(t,t) for t in cmd]
  for flag in ('-o','-MF'):
   if flag in cmd:cmd[cmd.index(flag)+1]='/tmp/me1-build/t2389/'+Path(cmd[cmd.index(flag)+1]).name
  if 'rcs' in cmd:
   cmd[cmd.index('rcs')+1]='/tmp/me1-build/t2389/'+Path(cmd[cmd.index('rcs')+1]).name
   cmd=[('/tmp/me1-build/t2389/'+Path(t).name) if t.endswith('.o') else t for t in cmd]
  safe.append(cmd)
 rebuild.append(dict(object=x['path'],commands=safe,materialize_git_blobs=materialize,include_precedence='Before running, remap recorded -I roots onto staged trees; freeze uncovered header bytes explicitly. Do not mix HEAD headers with historical source implicitly.',uncovered_headers=[h for r in x['receipts'] for h in r['uncovered_headers']],prerequisites=reason))
(O/'reconstruction.json').write_text(json.dumps(dict(task='T2389',executed=False,candidate_unchanged=True,objects=rebuild),indent=2)+'\n')
result=dict(task='T2389' ,candidate_changed=False,configuration_findings=['Inherited lift_sync and lift_dispatch were built with ME1_SERVICE_TEST; lift_threads with ME1_HOST_BENCH, and native_off_S.o remains selected. This audit proves F3-AF identity, not native-game activation. Delta4.2 must explicitly resolve the intended thread path before relaxed execution.'],rows=rows,summary=dict(collections.Counter(x['status'] for x in rows)),reconstruction='out/t2389/reconstruction.json; planning only, source hydration/header freeze required before compile',scope='Historic application sources/depfile headers and explicit compiler flags; system toolchain transitive dependencies not globally attested')
(O/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['summary'])
for x in rows:
 if x['status']=='GAP':print(Path(x['path']).name,[(Path(r['path']).name,r['issues']) for r in x['receipts']])
