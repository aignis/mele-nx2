"""Bind existing directed and native Vulkan evidence to the exact recomposed delta."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3502';O.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def win(p):return Path(p.replace('/mnt/v/','V:/'))
N=R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro';expected='af2f789623005a4951752c05cb66d82a583bc5f001ee8337f4413cff2e65caee';assert sha(N)==expected
sel=load(R/'out/t3490/link-selection.json');native=load(R/'out/t3444/native-receipt.json');direct=load(R/'out/t3444/receipt.json');backend=load(win(sel['archive']['backend']['receipt']))
nh={h['path']:h['sha256'] for h in native['pair'][0]['headers']['headers']};checks=[]
for gp,h in nh.items():
 selected=next(x for x in backend['headers'] if x['git_path']==gp);assert selected['sha256_before']==selected['git_blob_sha256']==h
 raw=subprocess.check_output(['git','show',selected['commit']+':'+gp]);assert hashlib.sha256(raw).hexdigest()==h
 previous=direct['sources'][gp];newline='exact'
 if hashlib.sha256(raw).hexdigest()!=previous:
  assert hashlib.sha256(raw.replace(b'\n',b'\r\n')).hexdigest()==previous;newline='prior directed fixture differs only by LF/CRLF'
 checks.append(dict(path=gp,selected_sha256=h,prior_directed_sha256=previous,source_binding=newline))
consumer_checks=[]
for row in sel['blackbox_consumers']:
 assert sha(win(row['path']))==row['sha256'];rec=load(win(row['receipt']));assert sha(win(row['receipt']))==row['receipt_sha256']
 for h in rec['headers']:
  if h['git_path'] in nh:assert h['sha256_before']==nh[h['git_path']]
 consumer_checks.append(dict(member=row['member'],sha256=row['sha256']))
# Recomposition restores exact control backend and HUD; it does not introduce new renderer source bodies.
for row in sel['base_backend_source_receipts']:
 if row['path'].endswith('backend.cpp'):actual=next(s['sha256_before'] for s in backend['sources'] if s['git_path']==row['path'])
 else:actual=next(h['sha256_before'] for h in backend['headers'] if h['git_path']==row['path'])
 assert actual==row['sha256']
assert len(direct['results'])==7 and all(x['returncode']==0 for x in direct['results'])
for r in direct['results']:
 text=(R/('out/t3444/'+r['case']+'.log')).read_text();assert r['stdout'].strip() in text
pairs=[]
for part in native['pair']:
 mode=part['mode'];d=R/'out/t3444'/mode;run=part['run'];assert run['rc']==0 and not run['timeout'];assert sha(win(run['command'][0]))==run['binary_sha256'];assert sha(win(run['command'][1]))==run['capture_sha256']
 for name in ['present-0.png','present-0.rgba']:assert sha(d/'outputs'/name)==part['outputs'][name]['sha256']
 pairs.append(dict(mode=mode,run=run,png=str(d/'outputs/present-0.png'),png_sha256=part['outputs']['present-0.png']['sha256'],rgba_sha256=part['outputs']['present-0.rgba']['sha256'],device=part['device']))
assert pairs[0]['rgba_sha256']==pairs[1]['rgba_sha256'];assert pairs[0]['png_sha256']==pairs[1]['png_sha256']
receipts=[R/'out/t3444/receipt.json',R/'out/t3444/native-receipt.json',R/'out/t3493/delivery.json',R/'out/t3493/bank.json',R/'out/t3490/isolation.json',R/'out/t3490/autonomous-evidence.json']
report=dict(task='T3502',nro_sha256=expected,status='PASS_REUSED_DIRECTED_AND_NATIVE_DELTA_EVIDENCE',header_checks=checks,consumer_checks=consumer_checks,control_backend_and_hud_identical=True,directed_cases=direct['results'],additional_recording=load(R/'out/t3493/bank.json'),native_pair=pairs,pixel_comparison=dict(rgba_equal=True,png_equal=True,differing_pixels=0),evidence=[dict(path=str(p),sha256=sha(p)) for p in receipts],limits=native['limits']+['Native pair reused by exact five-header delta and consumer identity; surrounding native backend remains the documented T3396 fixture, not the recomposed Switch binary.','Control backend/HUD restored by exact source hashes; autonomous objects conserved. No newly compiled delta requires another native run.','Alternative gate #872 only; neither rc=0 nor abort without frames is QEMU graphics or functional PASS.'])
(O/'applicability.json').write_text(json.dumps(report,indent=2));print('PASS applicability: five headers, thirteen consumers, seven directed cases, native RGBA/PNG identical')
