"""Read-only validation of both complete consumer replacement sets."""
from pathlib import Path
import json,hashlib,subprocess,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3376';G=['git','--git-dir='+str(R/'.git')]
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=json.loads((O/'objects.json').read_text());C=d['source_commit'];checked=0;blobs={};proof=[];toolchains=set()
archive=R/'out/t2181-f2/libvideocore-f2.a'
assert h(archive)=='c39c5846ddac01e902a4a15c75c0e75d1e44a327c702003aa2bdfd1dbb838579'
selected=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','t',str(archive)],text=True).splitlines()
assert set(selected)=={x['member'] for x in d['inventory']}
d['selected_archive']=dict(path='out/t2181-f2/libvideocore-f2.a',sha256=h(archive),members=len(selected))
inc=json.loads((O/'include-inventory.json').read_text());d['direct_sources_outside_archive']=sorted(p for p in inc if p.endswith('.cpp') and p not in {x.get('source') for x in d['inventory']})
assert len(d['inventory'])==187 and len({x['member'] for x in d['inventory']})==187
assert set(d['consumer_closure'])=={x['member'] for x in d['inventory'] if x['affected']}
for enabled in [0,1]:
 rows=[r for r in d['objects'] if r['enabled']==enabled];assert len(rows)==len(d['consumer_closure']);assert {r['member'] for r in rows}==set(d['consumer_closure'])
 for row in rows:
  assert h(row['path'])==row['sha256'] and h(row['receipt'])==row['receipt_sha256']
  r=json.loads(Path(row['receipt']).read_text());digest=r.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
  toolchains.add(r['toolchain']['compiler_sha256'])
  assert r['compile_returncode']==0 and r['object']['sha256']==row['sha256']
  assert '-DT3367_BLACKBOX_GUARD='+str(enabled) in r['command']
  assert not any(x.startswith(('-DT3363_','-DT3370_')) for x in r['command'])
  for x in r['sources']+r['headers']:
   assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
   gp=x['git_path']
   if gp not in blobs:blobs[gp]=hashlib.sha256(subprocess.check_output(G+['show',C+':'+gp])).hexdigest()
   assert blobs[gp]==x['sha256_before'],(row['member'],gp)
   checked+=1
  nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-u',row['path']],text=True)
  proof.append(dict(member=row['member'],enabled=enabled,provider_referenced='lift_diag_enabled' in nm,compiled_commit=r['sources'][0]['commit'],target_commit_blobs_equal=True))
assert len(toolchains)==1
assert any(p['enabled']==1 and p['provider_referenced'] for p in proof)
d.update(include_inventory_sha256=h(O/'include-inventory.json'),compiler_sha256=next(iter(toolchains)),status='PASS_COHERENT_OFF_ON_OBJECT_SETS_R0_PENDING',verified_git_entries=checked,unique_git_blobs=len(blobs),objects_manifest_sha256=h(O/'objects.json'),provider_references=proof,prior_bank=dict(path='out/t3367/bank.json',sha256=h(R/'out/t3367/bank.json'),repeated=False))
d['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
d['disk_free_bytes']={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}
vhd=Path('/mnt/c/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx');d['vhdx_bytes']=vhd.stat().st_size
(O/'receipt.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS',len(d['consumer_closure']),'consumers OFF/ON;',checked,'Git entries; R0 pending')
