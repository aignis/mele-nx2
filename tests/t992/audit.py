from pathlib import Path
import json,hashlib,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t992';tree=o/'tree'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((o/'delivery.json').read_text());assert sha(Path(d['base83_library']))==d['base83_sha256']
assert d['variant_delta']==['src__video_core__buffer_cache__buffer_cache.cpp.o']
manifest=json.loads((o/'source-tree.json').read_text());assert all(sha(tree/k)==v for k,v in manifest.items())
assert sha(o/'source-tree.json')==d['source_manifest_sha256']
plans=json.loads((o/'plan.json').read_text())
for variant,enabled in [('control-full',0),('probe-full',1)]:
 v=d['variants'][variant];assert v['probe_enabled']==bool(enabled) and v['hash_mode']=='HASH_FULL'
 assert sha(Path(v['library']))==v['sha256']
 for plan in plans:
  name=plan['object'];folder=o/variant
  assert sha(folder/name)==v['members'][name]
  if enabled and name!='src__video_core__buffer_cache__buffer_cache.cpp.o':folder=o/'control-full'
  cmd=json.loads((folder/(name+'.json')).read_text())
  assert '-DT8_HASH_DEFAULT=T8_HASH_FULL' in cmd
  assert Path(cmd[cmd.index('-c')+1]).is_relative_to(tree)
  for token in (folder/(name+'.d')).read_text().replace(chr(92)+chr(10),' ').split()[1:]:
   path=Path(token)
   if path.is_relative_to('/home/icasula') and ('/tree/' in token or '/renderer/switch_videocore/' in token or '/runtime/switch/source/' in token):assert path.is_relative_to(tree),token
# Probe call immediately precedes both branch copies of QueueFlush.
s=(r/'renderer/switch_videocore/nro32/src/video_core/buffer_cache/buffer_cache.cpp').read_text()
assert s.count('T992::BeforeQueueFlush(')==2
assert s.count('IsRegionGpuModified(page, bytes); });\n        ASSERT_MSG(T351::QueueFlush')==2
(o/'verification.json').write_text(json.dumps(dict(archive_audit='PASS',quick_regressions=['probe_off_no_effects','finish_before_generation_and_scan','gpu_owned_edge_pages_excluded','gpu_images_unhashed','initial_not_changed','direct_write_detected_same_generation','unchanged_content','hash_full_boot_reset','five_hash_modes','T400'],physical_validation=False),indent=2)+'\n')
print('PASS archive identities, all rebuilt objects/dependencies, one-object delta and call sites')
