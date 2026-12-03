from pathlib import Path
import hashlib,json,subprocess,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2756';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];git=lambda *a:subprocess.check_output(G+list(a));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());I=git('rev-parse','integration/me1').decode().strip();C='805f0fcd91ca9c4cc2539c0ab41f687b493ee0b4'
subprocess.run(G+['merge-base','--is-ancestor',C,I],check=True)
rows=[]
for task in ['t2715','t2731']:
 D=R/'out/t2753'/task;identity=read(D/'identity.json');v=read(D/'verification.json');isa=read(R/'out/t2753/isa'/task/'receipt.json');assert isa['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED'
 for n,a in v['artifacts'].items():assert sha(D/n)==a['sha256']
 for p,h in identity['selected'].items():assert sha(p)==h
 loads={l[5:].strip() for l in (D/'switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'};assert loads==set(identity['selected'])
 prior=read(R/'out/t2745'/task/'identity.json')['selected'];new={str(R/'out/t2753/objects'/task/(n+'.o'))for n in ['main','drv0']};inherited={p:h for p,h in identity['selected'].items()if p not in new};assert all(prior.get(p)==h for p,h in inherited.items())
 bindings=[]
 for n in ['main','drv0']:
  rec=read(R/'out/t2753/objects'/task/(n+'.receipt.json'))
  for x in rec['sources']+rec['headers']:
   assert hashlib.sha256(git('show',I+':'+x['git_path'])).hexdigest()==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];bindings.append(dict(path=x['git_path'],sha256=x['sha256_after']))
 tests=read(R/'out/t2753/objects'/task/'tests.json');assert all(t['rc']==0 for t in tests);assert 'RESULT: PASS'in (D/'check_nro.log').read_text()
 nro=next(n for n in v['artifacts']if n.endswith('.nro'));review=R/'out/t2753/review.json';assert read(review)['status']=='APPROVED_LIMITED_LIFETIME_CORRECTION_ONLY'
 receipt=dict(task='T2756',candidate=task,status='ELIGIBLE_DIAGNOSTIC_DELIVERY',nro=str(D/nro),sha256=sha(D/nro),bytes=(D/nro).stat().st_size,integration_commit=I,compiled_source_commit=C,compiled_source_commit_is_integration_ancestor=True,all_compiled_source_header_blobs_identical_to_integration=bindings,recipe='ME1_DELIVERY_TASK=t2753 ME1_PROBE_INPUT_ROOT=t2753/objects python3 scripts/t2745/compose.py probes; full targeted build: python3 scripts/t2753/build.py',gates=dict(run_link='PASS',check_nro='PASS',qemu=tests[-1],isa=dict(path=str(R/'out/t2753/isa'/task/'receipt.json'),sha256=sha(R/'out/t2753/isa'/task/'receipt.json')),review=dict(path=str(review),sha256=sha(review),author='Codex child /root/t2745_review; local independent reviewer',scope='Only T2753 lifetime corrections; existing full external T2751 review retained; no repeated complete review')),loads=identity['selected'],inherited_unchanged_vs_previously_audited_probe=inherited,new_objects=sorted(new),supersedes_blocked_old_nro=True,limits=['PARTIAL_DIAGNOSTIC inherited source-to-object provenance, no global provenance PASS','No physical compatibility or performance claim','No FTP; E4 authorized uploader'])
 (O/(task+'.json')).write_text(json.dumps(receipt,indent=2)+'\n');rows.append({k:receipt[k]for k in ['candidate','status','nro','sha256','bytes']})
smoke=read(R/'out/t2745/r0-legacy-smoke.json');assert smoke['rc']==-6
(O/'handoff.json').write_text(json.dumps(dict(task='T2756',integration=I,eligible=rows,calibration=dict(receipt='out/t2745/calibration/verification.json',isa='out/t2745/isa/calibration/receipt.json',status='INDEPENDENT; not awaited for probe delivery'),cp=dict(status='BLOCKED_SOURCE_OBJECT_ARCHIVE_COHERENCE',evidence='out/t2745/isa/t2736/blocked-archive-mismatch.json',promote=False),r0=dict(status='SMOKE_FAILED',rc=-6,revision='5082522023725c724f4d724afa27830c0558408b',evidence='out/t2745/r0-legacy-smoke.json',reason=smoke['stderr'],owners_reproduced=False),old_probe_hashes_promote=False),indent=2)+'\n');print(json.dumps(rows,indent=2))
