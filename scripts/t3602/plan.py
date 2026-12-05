import json,pathlib,subprocess,sys,hashlib
W=pathlib.Path(__file__).resolve().parents[2];R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3602';O.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t3177'));from check import archive_hashes,definitions
NM='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
def load(p):return json.loads(pathlib.Path(p).read_text())
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
cp=load(R/'out/t3597/link-selection.json');ctl=load(R/'out/t3591/link-selection.json');archive=R/'out/t3490/libvideocore-t3490.a';members=archive_hashes(archive);templates={};receipts=[]
for task in ['t3280','t3169','t3204','t3177-build','t3179','t3183-build','t3213','t3216','t3264','t3376','t3493','t3452/consumers','t3350','t3453','t3592/objects']:
 for rp in (R/'out'/task).glob('*.receipt.json'):
  rec=load(rp)
  if rec.get('producer_kind')!='compile_wrapper':continue
  name=rec['object']['name'];h=rec['object']['sha256']
  if members.get(name)==h:templates[name]=dict(member=name,receipt=str(rp),sha256=h)
  receipts.append((rp,rec))
selected=[];census={}
for label,selection in [('CP',cp),('CONTROL',ctl)]:
 assert selection['selected']['switch'].get(str(archive))==sha(archive)
 defs=definitions(archive);direct=[]
 for path,h in selection['selected']['switch'].items():
  if path.endswith('.o'):direct+=definitions(path)
 census[label]=dict(archive=str(archive),archive_sha256=sha(archive),definitions=defs+direct,provider_nm=subprocess.check_output([NM,'-g',str(R/'out'/('t3597'if label=='CP'else 't3591')/'switch-nx2.elf')],text=True).splitlines())
 census[label]['provider_nm']=[x for x in census[label]['provider_nm']if 'lift_vc_presentation_snapshot' in x];census[label]['requires_replacement']=True
# Every actual archive member that compiled the shared contract is rebuilt.
for name,row in sorted(templates.items()):
 rec=load(row['receipt'])
 if any(pathlib.Path(x['git_path']).name in ['t8_frame_profile.h','lift_vc_profile.h']for x in rec['headers']):selected.append(dict(row,kind='archive'))
required={x['member']for x in definitions(archive)};assert required<={x['member']for x in selected},required-{x['member']for x in selected}
# Direct selected consumers too, including definitions absent from archive.
for path,h in cp['selected']['switch'].items():
 if not path.endswith('.o'):continue
 matches=[(rp,rec)for rp,rec in receipts if rec['object']['sha256']==h]
 if not matches:continue
 rp,rec=matches[-1]
 if any(pathlib.Path(x['git_path']).name in ['t8_frame_profile.h','lift_vc_profile.h']for x in rec['headers']):selected.append(dict(member=pathlib.Path(path).name,receipt=str(rp),sha256=h,kind='direct',old_path=path))
assert set(load(W/'scripts/t3177/headers.json')['mandatory_members'])<={x['member']for x in selected}
assert any(x['member']=='backend.cpp.o'for x in selected)
(O/'census-before.json').write_text(json.dumps(census,indent=2));(O/'plan.json').write_text(json.dumps(dict(archive=str(archive),archive_sha256=sha(archive),units=selected),indent=2));print('PLAN',[(x['member'],x['kind'])for x in selected],flush=True)
