"""Local-only inventory/profile preparation from completed T2741 snapshot."""
import json,hashlib
from pathlib import Path
O=Path('V:/masseffect/me1-sw2/out/t2741');S=O/'snapshot'
r=json.loads((S/'receipt.json').read_text());assert r['complete'] and not r['remote_modified']
allowed={c['remote'] for c in r['configs']}
moves=[];restores=[]
for c in r['configs']:
 if c['exists']:
  p=Path(c['local']);assert p.stat().st_size==c['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==c['sha256']
 if c['remote'] not in allowed or not c['exists']:continue
 src=c['remote'];directory,name=src.rsplit('/',1);names={e['name'] for e in r['inventories'][directory]};n=0
 while True:
  suffix='.saved-T2743'+('-'+str(n) if n else '')
  if name+suffix not in names:break
  n+=1
 move=dict(source=src,destination=src+suffix,bytes=c['bytes'],sha256=c['sha256']);moves.append(move);restores.insert(0,dict(move,source=move['destination'],destination=src))
def save(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
save('profile-quarantine.json',dict(status='PREPARATION_ONLY_REVALIDATE_BEFORE_USE',moves=moves))
save('profile-restore.json',dict(status='PREPARATION_ONLY_NEVER_OVERWRITE_DESTINATIONS',moves=restores))
base=json.loads(Path('V:/masseffect/me1-sw2/out/t2739/session.json').read_text());base['snapshot']=dict(receipt=str(S/'receipt.json'),sha256=hashlib.sha256((S/'receipt.json').read_bytes()).hexdigest(),finished_utc=r['finished_utc'],requires_live_revalidation=True,configuration_states=r['configs']);base['configuration']['snapshot_status']='READ_ONLY_VERIFIED_AT_T2741_NOT_CURRENT_AT_MORNING';base['remote_modified']=False
save('session.json',base);save('sd-inventory.json',dict(source_receipt=str(S/'receipt.json'),inventories=r['inventories'],control=r['control'],archived=False))
save('receipt.json',dict(task='T2741',status='READ_ONLY_SNAPSHOT_VERIFIED',snapshot=base['snapshot'],completed_batch_connections=r['connections'],prior_local_error_receipt='out/t2741/receipt-incomplete.json',attempted_batches=2,remote_modified=False,nro_downloaded=False,control=r['control'],profile_states=[dict(remote=c['remote'],exists=c['exists'],sha256=c.get('sha256'),bytes=c.get('bytes')) for c in r['configs']],quarantine_count=len(moves),restore='Profile moves are LOCAL manifests only; revalidate all source content AND free destinations before any morning mutation; new overlay/flags must be quarantined before restore; preserve initial absences.'))
print('VERIFIED',[(c['remote'],c['exists'],c.get('bytes')) for c in r['configs']])
# T2743: evaluate the existing snapshot and prepare explicit, reversible profiles.
# This program is local-only, including its real-client tests below.
import posixpath
import re,subprocess,importlib.machinery,importlib.util,contextlib,io
from unittest.mock import patch
R=Path(__file__).resolve().parents[2]
elf=Path('V:/masseffect/me1-sw2/out/t2643/switch.elf')
elf_bytes=elf.read_bytes()
assert hashlib.sha256(elf_bytes).hexdigest()=='a7560d92cb6b665c592f2e8fb32ad5c32f91a46b4c6bff2f3d6ed299dd8ddd89'
literals=sorted({x.decode() for x in re.findall(rb'[ -~]{5,}',elf_bytes) if b'sdmc:' in x and any(y in x for y in (b'.cfg',b'.enable'))})
effects={
 'overlay.cfg':'hud=1 apm=0 fps=60 refresh_ms=1000 resolution=0; Original at boot. apm forced Normal at boot; does not set exact clocks. .bak fallback must also be inventoried.',
 'me1-115-a.cfg':'0: candidate A OFF; renderer synchronization experiment; missing/malformed OFF (Candidate115::Read).',
 'me1-115-b.cfg':'0: candidate B OFF; renderer synchronization experiment; missing/malformed OFF (Candidate115::Read).',
 'me1-imported-snapshot.cfg':'0: imported snapshot OFF (T1285::Freeze first byte must be 1).',
 'me1-sparse-guard.cfg':'0: sparse guard requested OFF; keep explicit bytes, not inferred absence/default.',
 'calibration.enable':'Absent; only calibration composition reads opt-in; requires autobench absent, manual mark; no scene readiness claim.',
 'autobench.cfg':'Absent; replay may alter inputs/timing; never enable in this batch.',
 'me1-drv0.cfg':'Absent; standalone DRV0 exact bytes 31 0a opt-in; not game performance.',
 'me1-drv0-interactive.cfg':'Absent; standalone result display opt-in 31 0a; no implicit enable.',
 'me1-gpu-timestamp.cfg':'Absent; standalone GPU timestamp probe exact bytes 31 0a opt-in; not game performance.'}
evaluation=[]
for c in r['configs']:
 name=c['remote'].rsplit('/',1)[1]
 evaluation.append(dict(remote=c['remote'],exists=c['exists'],bytes=c.get('bytes'),sha256=c.get('sha256'),
  content_hex=Path(c['local']).read_bytes().hex() if c['exists'] else None,
  t2592_literal_present='sdmc:'+c['remote'] in literals,
  interpretation=effects.get(name,'Historical flag: no literal reader in exact T2592 ELF; no corresponding reader in standalone probe main/workflow. Quarantine conservatively; do not infer active effects from filename.'),
  policy='quarantine original; restore exact bytes/absence'))
# Exact files installed only after all old paths have been quarantined and absences revalidated.
payload=O/'profiles';payload.mkdir(exist_ok=True)
common={'/me1/overlay.cfg':b'hud=1\napm=0\nfps=60\nrefresh_ms=1000\nresolution=0\n'}
for name in ('me1-115-a.cfg','me1-115-b.cfg','me1-imported-snapshot.cfg','me1-sparse-guard.cfg'):
 common['/switch/'+name]=b'0\n'
profiles={}
for profile,extra in [('PERFORMANCE_OFF_ORIGINAL',{}),('CALIBRATION_ONLY',{'/me1/calibration.enable':b'T2717 CALIBRATION ONLY\n'}),('DRV0_ONLY',{'/switch/me1-drv0.cfg':b'1\n'}),('TIMESTAMPS_ONLY',{'/switch/me1-gpu-timestamp.cfg':b'1\n'}),('CP_CAPTURE_PENDING_CONTRACT',{})]:
 values=dict(common,**extra);files=[];retire=[]
 for remote,raw in values.items():
  target=payload/(profile+'-'+remote.rsplit('/',1)[1]);target.write_bytes(raw)
  h=hashlib.sha256(raw).hexdigest();files.append(dict(local=str(target),remote=remote,bytes=len(raw),sha256=h))
  retire.append(dict(source=remote,destination=remote+'.saved-T2743-'+profile.replace('_','-'),bytes=len(raw),sha256=h))
 save('profile-'+profile+'-put.json',dict(files=files))
 save('profile-'+profile+'-retire.json',dict(moves=retire))
 profiles[profile]=dict(put_manifest=str(O/('profile-'+profile+'-put.json')),retire_manifest=str(O/('profile-'+profile+'-retire.json')),
  expected_present={p:raw.hex() for p,raw in values.items()},expected_absent=sorted(allowed-set(values)),
  ready=profile != 'CP_CAPTURE_PENDING_CONTRACT',
  gate='LOCAL_RECIPE_ONLY: morning revalidation + approved NRO gates + absent destinations + overlay backup inventory required')
profiles['CALIBRATION_ONLY']['source']='entrega/2734-typed-point@a042abc0:runtime/switch/source/lift_calibration_switch.c:37-39 exact content'
profiles['CP_CAPTURE_PENDING_CONTRACT']['pending']='T2736 exact path/content/limits not delivered; current put is common baseline only.'
uncertainties=[
 'ELF literal presence is corroborating evidence, not full source/object provenance; inherited object coverage remains partial. No literal absence claim for constructed paths.',
 'overlay.cfg.bak EXISTS in T2741 inventory (66bytes), but content/hash was NOT collected. It is a reader fallback (lift_overlay_load). Download/hash and preserve/quarantine before use. No clean-profile certification yet.',
 'Overlay writes may change primary/backup during run. Static retire manifests are valid only for unchanged content and free destination; if changed, take fresh small-file snapshot and regenerate verified moves. Never overwrite a backup or delete a file.',
 'Exact998/1007/3200 clocks are not established by any of17 states; verify measured clock log in each run. GFX_DIAG is runtime overlay state, require fresh process and OFF log, never infer from flags.',
 'Standalone probe sources inspected, but no final approved NRO for pending slots. Recheck final ELF readers and gates on composition.',
 'Snapshot is historical; revalidate contents, absences and free .saved destinations immediately before mutation; only between completed runs.'
]
base['configuration'].update(evaluation=evaluation,profiles=profiles,uncertainties=uncertainties,
 transition='Revalidate all17 states plus overlay.cfg.bak; preserve each original byte/absence. tools/sw2_ftp profile-move profile-quarantine.json; verify all target paths absent BEFORE put-batch profile-*-put.json. Never run CP placeholder. Verify exact profile and restart process. After completion re-snapshot generated/changed files; profile-move to fresh saved names; all17 paths absent before reverse profile-restore.json. Verify every original SHA/absence. No overwrites/deletion.',
 restore='Restore exact original12 files and5 absences after retiring all generated files. Also preserve/restore overlay.cfg.bak once inventoried. Abort on mismatch or occupied backup; no automatic retry after ambiguous rename.')
base['configuration']['snapshot_status']='17_STATES_EVALUATED_BACKUP_AND_LIVE_REVALIDATION_REQUIRED'
base['configuration']['reader_evidence']=dict(elf=str(elf),elf_sha256=hashlib.sha256(elf_bytes).hexdigest(),config_literals=literals,
 source_refs=['out/t2309-f3/source/runtime/switch/source/lift_overlay.c:189,241','out/t2309-f3/source/runtime/switch/source/lift_perf.c:28,39','integration/me1:renderer/base133/layers/01/backend.cpp:475-480 (source reference, not inherited-object provenance)','out/t2715/source/main.cpp:23,67;workflow.h:26','out/t2731/source/main.cpp:24'])
save('session.json',base)
# Existing tools/sw2_ftp with fake transport, sockets blocked throughout.
loader=importlib.machinery.SourceFileLoader('profiles_ftp',str(R/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);ftp=importlib.util.module_from_spec(spec);loader.exec_module(ftp)
class Fake:
 def __init__(self,files):self.files=dict(files);self.renames=[];self.directory="/"
 def path(self,p):return posixpath.normpath(posixpath.join(self.directory,p))
 def cwd(self,p):self.directory=self.path(p)
 def voidcmd(self,p):return '200'
 def size(self,p):return len(self.files[self.path(p)])
 def retrbinary(self,cmd,cb):cb(self.files[cmd.removeprefix('RETR ')])
 def rename(self,a,b):
  a,b=self.path(a),self.path(b);assert b not in self.files;self.files[b]=self.files.pop(a);self.renames.append((a,b))
 def close(self):pass
 def storbinary(self,cmd,stream,blocksize):self.files[self.path(cmd.removeprefix('STOR '))]=stream.read()
original={c['remote']:Path(c['local']).read_bytes() for c in r['configs'] if c['exists']}
def run_move(f,name):
 args=ftp.build_parser().parse_args(['profile-move',str(O/name),'--receipt',str(O/'dry-profile-move.json')])
 inv=lambda f,d:[p.rsplit('/',1)[1] for p in f.files if p.rsplit('/',1)[0]==d]
 with patch.object(ftp,'ftp_connect',return_value=f),patch.object(ftp,'list_entries',side_effect=inv):return ftp.cmd_profile_move(args)
checks=[]
with patch('socket.socket',side_effect=AssertionError('NETWORK_FORBIDDEN')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
 for profile in profiles:
  if not profiles[profile]['ready']:continue
  f=Fake(original);assert run_move(f,'profile-quarantine.json')==0
  assert not (allowed & set(f.files))
  args=ftp.build_parser().parse_args(['put-batch',str(O/('profile-'+profile+'-put.json')),'--receipt',str(O/'dry-profile-put.json'),'--attempts','1'])
  with patch.object(ftp,'ftp_connect',return_value=f):assert ftp.cmd_put_batch(args)==0
  assert {p:f.files[p].hex() for p in allowed if p in f.files}==profiles[profile]['expected_present']
  assert run_move(f,'profile-'+profile+'-retire.json')==0
  assert run_move(f,'profile-restore.json')==0
  assert {p:f.files[p] for p in allowed if p in f.files}==original
  checks.append(profile+': real client quarantine/put/retire/restore all17 states PASS')
 for kind in ('changed_content','occupied_backup'):
  f=Fake(original);first=moves[0]
  if kind=='changed_content':f.files[first['source']]=b'changed'
  else:f.files[first['destination']]=b'occupied'
  assert run_move(f,'profile-quarantine.json')==3 and not f.renames
  checks.append(kind+': rejected before first RNFR PASS')
save('profile-checks.json',dict(task='T2743',remote_modified=False,connections=0,transport='FAKE_LOCAL_ONLY sockets blocked',checks=checks,states=len(evaluation),tool_sha256=hashlib.sha256((R/'tools/sw2_ftp').read_bytes()).hexdigest(),uncertainties=uncertainties))
print('T2743 PASS:',len(evaluation),'states;',len(checks),'offline checks;0 connections; backup/live revalidation pending')
