from pathlib import Path
import json,hashlib,struct,zlib,subprocess,datetime,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1984-witness-v2';W=R/'out/wt-e2-fixed'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
a,b=[json.loads((O/('semantic-0'+str(i)+'.json')).read_text()) for i in [1,2]]
assert a['rc']==b['rc']==0
x,y=[json.loads(v['stdout']) for v in [a,b]]
assert y['monotonic']-x['monotonic']>=30
for k in ['world','source','logical_map','controller','pawn','transform_hex','property_metadata_checked']:assert x[k]==y[k],k
assert x['logical_map']=='MapNOR01' and x['property_metadata_checked']
save=R/'out/thor-console-saves-20261202/268435457/M1.John00@01/John00_01.ps4sav';payload=zlib.decompress(save.read_bytes()[24:]);assert struct.unpack_from('<I',payload)[0]==50
at=payload.index(b'MapNOR01\0');assert struct.unpack_from('<I',payload,at-4)[0]==9;transform=payload[at+13:at+37];assert transform.hex()==x['transform_hex']
m=json.loads((O/'manifest.json').read_text());assert sha(O/'lift-host-thor133-t1984')==m['binary']['sha256']
# Windows paths for artifacts generated in WSL.
retained=[]
for i in m['retained_inputs']:
 p=Path(i['path'].replace('/mnt/v/','V:/'))
 if i['path'].startswith('/mnt/v/'):
  assert sha(p)==i['sha256'];retained.append(i)
# The Linux-only corpus remains explicitly retained-by-hash, not source accredited.
proof=json.loads((O/'startup-proof.json').read_text());stop=json.loads((O/'process-stop.json').read_text());assert stop['stopped']
inv=json.loads((O/'save-inventory.json').read_text())
for f in inv['files']:
 for root in [Path(inv['original_root']),Path(inv['working_root'])]:assert sha(root/f['relative'])==f['sha256']
qlog=O/'qemu.log';assert 'PASS_T1957:' in qlog.read_text() and 'PASS_QEMU:' in qlog.read_text()
records=[]
for p in sorted(O.glob('*-receipt.json')):
 v=json.loads(p.read_text());assert v['compile_returncode']==0
 for item in v['sources']+v['headers']:assert item['git_blob_sha256']==item['sha256_before']==item['sha256_after']
 records.append(dict(path=str(p.relative_to(R)),sha256=sha(p),source_commit=v['sources'][0]['commit']))
result=dict(task='T1984',hito=97,status='PASS_CPU_NORMANDY_RESTORATION',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='4626c2106b6a83c9a83fff48d82fbe3fdd224ed4',inherited_delivery='8c8598e93b4d1f92602a92a4038e5d15669b5c4b',bank_binary=m['binary'],heap=dict(bytes=1073741824,evidence='out/t1966-thor-1g-continuation/handoff.json',original_600s_heap_test_reused=True),restoration=dict(logical_map=x['logical_map'],logical_map_property='SFXSaveGame.m_sMapName',logical_map_offset=x['map_field'],base_package='BIOA_PRO00',world=x['world'],controller=x['controller'],pawn=x['pawn'],property_offsets={k:x[k] for k in ['controller_pawn_offset','pawn_controller_offset','location_offset','rotation_offset']},manual_save_sha256=sha(save),position=list(struct.unpack('<fff',transform[:12])),rotation=list(struct.unpack('<iii',transform[12:])),same_serialized_and_pawn_transform=True,stable_seconds=y['monotonic']-x['monotonic'],typed_property_metadata_checked=True,source_property_size=1344,semantic_observations=[dict(path='out/t1984-witness-v2/semantic-0'+str(i)+'.json',sha256=sha(O/('semantic-0'+str(i)+'.json'))) for i in [1,2]]),start_utc=proof['start_utc'],end_utc=proof['end_utc'],returncode=proof['returncode'],stop_reason='Controlled SIGINT after criterion passed; runtime returns 124 on stop',fatal_lines=proof['fatal_lines'],processes_stopped=stop['stopped'],qemu=dict(status='PASS',log_sha256=sha(qlog)),new_compile_receipts=records,local_v_inputs_reverified=len(retained),console_originals_verified=len(inv['files']),claims=dict(CPU_Normandy_restoration=True,Switch_equivalence=False,renderer_equivalence=False,profiling=False),limits=['CPU loading bank only; 1GiB heap differs from console.','SFXSaveGame.m_sMapName is logical identity; BIOA_PRO00 root alone was never used as proof.','Exploratory engine+0x3cc8 hit is outside reflected class size0xa89 and is excluded.','Corpus inherited by hash retains known provenance gap.','First input schedule rejected before guest entry; first observer attempt stopped to replace WorldInfo label with typed actor enumeration.','Stable stationary state does not establish movement, rendering or performance.'],evidence=dict(startup_log='out/t1984-witness-v2/device/startup.log.gz',startup_log_sha256=sha(O/'device/startup.log.gz'),state_witness='out/t1984-witness-v2/device/t1984-state.jsonl',state_witness_sha256=sha(O/'device/t1984-state.jsonl'),process_stop='out/t1984-witness-v2/process-stop.json'),next='Handoff to E4 under T1988; F1a only1.1+1.2 next')
assert not result['fatal_lines']
(O/'receipt.json').write_text(json.dumps(result,ensure_ascii=True,indent=2)+'\n');print(result['status'],'stable',result['restoration']['stable_seconds'],'processes_stopped',stop['stopped'])
