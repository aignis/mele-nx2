"""Read-only configuration compatibility of exact T3264/T3490 NROs."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3532';O.mkdir(exist_ok=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def load(p):return json.loads(p.read_text())
def win(p):return Path(p.replace('/mnt/v/','V:/'))
def source(receipt):
 d=load(receipt);s=d['sources'][0];b=subprocess.check_output(['git','show',s['commit']+':'+s['git_path']]);assert hashlib.sha256(b).hexdigest()==s['sha256_before']==s['sha256_after'];return b.decode(),dict(receipt=str(receipt),receipt_sha256=sha(receipt),source=s)
cp=R/'out/t3224/switch/r0v3_capture.o';text,src=source(Path(str(cp)+'.receipt.json'));ch=sha(cp);assert ch=='7f73db35735863ce2f128bae6a49c4678d5ffe5b6d0316035163767a8133c0e0'
arm=text[text.index('extern "C" void lift_r0v3_arm(){'):text.index('#ifdef R0V3_TEST',text.index('extern "C" void lift_r0v3_arm(){'))]
assert 'lift_diag_enabled' not in arm and 'me1-r0v3.cfg' in arm and "b[0]=='3'?6" in arm and 'r0v3_begin(path' in arm
assert 'if(!explicit_admission_arm)' in arm and 'me1-r0v3.scene' in arm
assert 'explicit_admission_arm=true;lift_r0v3_arm();explicit_admission_arm=false;' in text
assert 'if(explicit_admission_arm&&r0p_mode()==6)' in text
assert 'ticket_capture.manual=false;settled=false;visible=1;joint_begin_capture();r0p_begin(path)' in text
(O/'selected-arm.cpp.txt').write_text(arm)
rows=[]
for task,nro in [('t3264','T3264-OFF-ME1.nro'),('t3490','T3490-BLACKBOX-AUTO-ME1.nro')]:
 root=R/'out'/task;selection=load(root/'link-selection.json');assert selection['selected']['switch'][cp.as_posix().replace('V:/','/mnt/v/')]==ch
 m=(root/'switch.map').read_text();assert 'r0v3_capture.o' in m and 'lift_r0v3_arm' in m
 b=(root/nro).read_bytes();assert b'sdmc:/switch/me1-r0v3.cfg' in b
 rows.append(dict(task=task,nro=str(root/nro),nro_sha256=hashlib.sha256(b).hexdigest(),selection_sha256=sha(root/'link-selection.json'),map_sha256=sha(root/'switch.map'),selected_capture_sha256=ch))
backend,bs=source(R/'out/t3493/backend.cpp.o.receipt.json');assert 'T2736::Arm();' in backend
assert bs['source']['sha256_before']=='7500aeb52671bed8c6a51da205860d0ed4ceb238dbeafd6dd7bcd48e1c024bf1'
context,cs=source(R/'out/t3179/lift_capture_context.o.receipt.json');assert 'lift_r0v3_request_capture();' in context
prior=[]
for n in ['complete-reader.json','invalid-config-spec.json','reject-spec.json']:
 p=R/'out/t3457'/n;load(p);prior.append(dict(path=str(p),sha256=sha(p),scope='Existing T3457 directed producer/reader; no assertion of physical validation or of old capture source equivalence'))
result=dict(task='T3532',status='CONFIG_3_CANNOT_BE_PRESTAGED_FOR_GUARANTEED_OFF',artifacts=rows,capture=src,backend=bs,mark_context=cs,existing_tests=prior,guarantee=['Both exact NROs select identical r0v3_capture.o, retain renderer init T2736::Arm and mark request path.', 'Without scene marker, config bytes 33 0a select mode 6 at renderer init and start diagnostic totals; menu diagnostic OFF is not consulted.', 'Scene marker bypasses init only. Explicit mark consumes admission request and calls arm with explicit_admission_arm=true, ignoring scene marker. This can start ticket capture even with menu diagnostic OFF.', 'Absent cfg returns before r0p_configure/r0v3_begin at init and explicit mark. Therefore absence, rather than menu OFF or scene marker alone, is required for these two performance runs.'],procedure_for_E4=['Before launching T3264 or T3490 ensure /switch/me1-r0v3.cfg is absent; keep menu diagnosis OFF and existing autonomous 100 s configuration.', 'If cfg already exists, preserve it by tools/sw2_ftp RNFR/RNTO to a unique inactive filename; do not delete or overwrite it. Verify active path absent.', 'Only after both performance executions close, before launching T3457, install /switch/me1-r0v3.cfg with exactly two bytes 33 0a (3 plus LF, no BOM/CRLF). Verify content/size using tools/sw2_ftp.', 'Follow T3457 guide for scene marker and explicit capture mark; cfg presence alone is not evidence that capture was admitted or closed.', 'If diagnostic execution precedes either performance run, move active cfg aside before launching that performance run. Changes apply before launch, not during a running NRO.'],no_NRO_mutation=True,no_compilation=True,no_FTP=True,limits='Source/object selection and linked map/string guarantee; no new runtime test or complete provenance/physical PASS.')
(O/'receipt.json').write_text(json.dumps(result,indent=2));print(result['status']);print([(x['task'],x['nro_sha256'][:12]) for x in rows])
