"""Verify all targeted receipts and archive membership; publish composition inputs, never a NRO."""
from pathlib import Path
import json,hashlib,shutil,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2611');M=Path('metadata/tasks/T2611');M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'archive.json').read_text());d=json.loads((O/'objects.json').read_text());assert len(d['objects'])==11
for x in d['objects']:
 r=json.loads(Path(x['receipt']).read_text());assert r['compile_returncode']==0 and sha(x['path'])==r['object']['sha256']==x['sha256']
 assert all(z['commit']==d['source_commit'] and z['git_blob_sha256']==z['sha256_before']==z['sha256_after'] for z in r['sources']+r['headers'])
 deps=json.loads((O/(x['member']+'.dependencies.json')).read_text())
 for p,h in deps.items():
  if any(p.endswith('/'+s) for s in ['video_core/texture_cache/image.h','video_core/texture_cache/sampler.h','video_core/texture_cache/texture_cache.h','common/intrusive_lru_cache.h','common/stable_slot_vector.h']):
   assert p.startswith('/mnt/v/masseffect/me1-sw2/out/t2611/work/source/'),p
assert sum(x['recompiled'] for x in a['members'])==11
link=dict(task='T2611',source_commit=d['source_commit'],baseline=a['baseline_path'],baseline_sha256=a['baseline_sha256'],replacement_archive=a['path'],replacement_sha256=a['sha256'],member_count=len(a['members']),recompiled_members=[x['member'] for x in d['objects']],composition='Replace renderer archive only in a clean F4 link recipe; use matching whole archive group flags and unchanged other F4 inputs. Never select old individual renderer objects after this archive.',gates=['Final NRO requires QEMU/check_nro/ISA/review; no FTP authorized here.'],provenance='PARTIAL: 11 generated compile receipts; inherited members and external headers preserved by hash, not newly accredited.')
(O/'link-recipe.json').write_text(json.dumps(link,indent=2)+'\n')
for f in ['archive.json','objects.json','bank.json','syntax.json','budget.json','link-recipe.json']:shutil.copy2(O/f,M/f)
for p in O.glob('*.receipt.json'):shutil.copy2(p,M/p.name)
rec=dict(task='T2611',status='PASS_TARGETED_SWITCH_ARCHIVE_PARTIAL_PROVENANCE',source_commit=d['source_commit'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),disk_free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v']},artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.suffix in ['.a','.o','.json']},limits=['No NRO, upload or measured improvement.','Pool budget counts backing, vector element allocations and controls, excludes allocator overhead/fragmentation and sampler map/image GPU resources.'])
(O/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n');shutil.copy2(O/'receipt.json',M/'receipt.json');print('PASS 11 objects; archive',len(a['members']),'members',a['sha256'])
