"""Preserve the single T1953 attempt; deliberately no restoration claim from array counts."""
from pathlib import Path
import json,hashlib,subprocess,struct,zlib,gzip,shutil,collections,datetime
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1953-thor-console-load';D=W/'out/t1953-thor-console-load'
D.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
m=json.loads((O/'manifest.json').read_text());run=json.loads((O/'startup-proof.json').read_text());inv=json.loads((O/'save-inventory.json').read_text());test=json.loads((O/'test.json').read_text());rec=json.loads((O/'main-receipt.json').read_text())
assert test['status']=='PASS_QEMU' and rec['compile_returncode']==0
assert sha(O/'lift-host-thor133-t1953')==m['binary']['sha256']==run['binary_sha256']
assert sha(O/'main.o')==rec['object']['sha256']
checks=[]
for x in rec['sources']+rec['headers']:
 b=subprocess.check_output(['git','-C',str(W),'show',x['commit']+':'+x['git_path']]);actual=hashlib.sha256(b).hexdigest();assert actual==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];checks.append(dict(path=x['git_path'],commit=x['commit'],sha256=actual))
assert set(run['pad_masks'])<={'0x0','0x4000'} and len(m['corpus'])==466 and len(m['tables133'])==8
changes=[]
for x in inv['files']:
 assert sha(Path(inv['original_root'])/x['relative'])==x['sha256']==sha(Path(inv['working_root'])/x['relative'])
 p=O/'device/savedata-after'/x['relative'];changes.append(dict(path=x['relative'],before_sha256=x['sha256'],after_sha256=sha(p) if p.exists() else None))
assert all(x['before_sha256']==x['after_sha256'] for x in changes)
events=run['application_witnesses'];by_pc=collections.defaultdict(list)
for e in events:by_pc[e['guest_pc']].append(e)
a=by_pc['0xcb0428'][0];b=by_pc['0xcb0500'][0]
source=bytes.fromhex(a['source_bytes']['hex']);before=bytes.fromhex(a['rbx_destination']['hex']);after=bytes.fromhex(b['rbx_destination']['hex'])
u32=lambda b,o:struct.unpack_from('<I',b,o)[0]
array=dict(source=a['source'],r15=a['registers'][15],destination=a['registers'][20],source_count=u32(source,0x360),before_count=u32(before,0x70),after_count=u32(after,0x70),before_capacity=u32(before,0x74),after_capacity=u32(after,0x74),source_data=hex(struct.unpack_from('<Q',source,0x358)[0]),destination_data=hex(struct.unpack_from('<Q',after,0x68)[0]),payload_equal=None)
assert array['source']==array['r15']==b['source'] and array['source_count']==array['after_count']
position=struct.pack('<fff',-5195,10688.1045,-36077.84375);rotation=struct.pack('<iii',0,16384,0)
saves=[]
for slot in inv['slots']:
 p=next((Path(inv['working_root'])/'268435457'/slot['directory']).glob('*.ps4sav'));payload=zlib.decompress(p.read_bytes()[24:]);saves.append(dict(kind=slot['kind'],directory=slot['directory'],file_sha256=sha(p),payload_sha256=hashlib.sha256(payload).hexdigest(),expected_position_byte_offset=payload.find(position),expected_rotation_byte_offset=payload.find(rotation),saved_map_strings=slot['saved_map_strings']))
options=[]
for k,v in a.items():
 if k.startswith('url_option_') and v['readable']:
  raw=bytes.fromhex(v['hex']);s=raw.decode('utf-16-le','replace').split(chr(0))[0];options.append(dict(snapshot=k,address=v['address'],text=s))
assert any(x['text']=='LoadFromSave' for x in options)
# Preserve ordering evidence without inventing a deserializer/dataflow association.
ordered=[];sequence=0
with gzip.open(O/'device/startup.log.gz','rt',encoding='utf-8',errors='replace') as f:
 for line_no,line in enumerate(f,1):
  if line.startswith(('T1953_EVENT','T1948_RETURN','T1948_IDENTITY','T1948_RELEASE')) or (line.startswith('T1943_FILE') and '/savedata0/' in line):ordered.append(dict(line=line_no,text=line.rstrip()))
neutral=[e for e in events if e['neutral_count']];worlds=run['world_witnesses']
result=dict(task='T1953',status='BOUNDED_PARTIAL_RETURN_THEN_TRAP_GUARD_148',source_commit=m['source_commit'],baseline_commit='b4f080ffb3cd1c0532a51f66d727ee6a8d0bc3ba',binary=m['binary'],compile_blob_checks=checks,provenance='PARTIAL_DIAGNOSTIC; inherited objects retained by hash, not rebuilt',corpus_count=len(m['corpus']),table_count=len(m['tables133']),ret_probe=m['ret_probe'],application_probes=m['application_probes'],ordered_events=[dict(order=e['order'],slot=e['slot'],guest_pc=e['guest_pc'],world=e['world'],source=e['source'],neutral_count=e['neutral_count']) for e in events],load_from_save_options=options,array_copy=array,save_evidence=saves,source_save_binding=dict(status='TEMPORAL_ONLY_NOT_DATAFLOW_PROVEN',observed_source=a['source'],latest_open_before_load='John00_01.ps4sav',file_events_and_witness_order=ordered,limits='Both save slots were opened during enumeration; no deserialization buffer-to-object hook; slot binding is not certified'),transform=dict(expected_position=[-5195,10688.1045,-36077.84375],expected_rotation=[0,16384,0],source_window_bytes=len(source),position_offset_in_window=source.find(position),rotation_offset_in_window=source.find(rotation),applied_transform=None,status='NOT_ACREDITED',reason='0xcb0411-0xcb0488 copies array source+0x358 to destination+0x68; counts are not actor position or rotation. Payload memory and actual transform target were not read back.'),all_return_worlds=worlds,neutral_release_observed=bool(neutral),neutral_snapshots=[dict(order=e['order'],world=e['world'],source=e['source'],count=e['neutral_count']) for e in neutral],stable_after_release=False,stop=dict(returncode=run['returncode'],start_utc=run['start_utc'],end_utc=run['end_utc'],guard='148 is t1948_trap rejecting unexpected PC or guest-base mismatch',pc=None,reason='Legacy guard exits without logging unexpected context; exact PC not captured; no attribution to game failure or witness bug'),fatal_lines=run['fatal_lines'],trace=dict(path='device/startup.log.gz',sha256=sha(O/'device/startup.log.gz'),bytes=(O/'device/startup.log.gz').stat().st_size,remote_size_verified=run['remote_gzip_bytes']),originals_unchanged=True,save_files_unchanged=changes,pad_masks=run['pad_masks'],claims=dict(Normandy=False,restored=False,stable=False,sampling=False,physical_Switch=False),limits=['One Thor game attempt only; no rerun after guard exit','Legacy T1948_IDENTITY match/script fields still describe exact MapNOR01 predicate; BIOA candidate separately disables CROSS, evidenced by neutral read','Return frame locals and entry original_url are not valid URL evidence; URL options captured at 0xcb0428 are valid','No source object to selected save dataflow proof; no logical MapName readback; no actual transform application readback','No profile, renderer, NRO or Switch changes'])
(O/'delivery.json').write_text(json.dumps(result,indent=2)+'\n')
(O/'witness-excerpt.log').write_text('\n'.join(x['text'] for x in ordered)+'\n')
# Only text receipts; saves, guest image, ELF and trace stay outside Git.
files=[p for p in O.iterdir() if p.suffix=='.json']+[O/'qemu.log',O/'witness-excerpt.log',O/'main-build.log',O/'device/application-witness.jsonl',O/'device/world-witness.jsonl']
for p in files:shutil.copyfile(p,D/p.name)
(D/'.gitattributes').write_bytes(b'* -text\n')
print(result['status'],'events',len(events),'source count',array['source_count'],'destination',array['before_count'],'->',array['after_count'],'neutral',len(neutral));print('PRESERVED',len(files),'text artifacts')
