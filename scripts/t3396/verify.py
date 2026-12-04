"""Verify isolated Vulkan-Hpp closure and the unchanged legacy capture; never R0 PASS."""
from pathlib import Path
import hashlib,json,subprocess,re,gzip,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3396'
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=json.loads((O/'objects.json').read_text());assert len(d['objects'])==64
blobs={};entries=0;vk_headers={};generated=[]
for row in d['objects']:
 assert h(row['path'])==row['sha256'] and h(row['receipt'])==row['receipt_sha256'];q=json.loads(Path(row['receipt']).read_text());body={k:v for k,v in q.items()if k!='receipt_digest_sha256'};assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==q['receipt_digest_sha256'];assert q['compile_returncode']==0 and q['object']['sha256']==row['sha256'];assert '-DNDEBUG'not in q['command']
 vk=[x for x in q['headers']if x['git_path']=='include/vulkan/vulkan.hpp'];assert len(vk)==1;vk_headers[row['name']]=vk[0]['sha256_before']
 for x in q['sources']+q['headers']:
  assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256'];key=(x['repo'],x['commit'],x['git_path'])
  if key not in blobs:blobs[key]=hashlib.sha256(subprocess.check_output(['git','-C',key[0],'show',key[1]+':'+key[2]])).hexdigest()
  assert blobs[key]==x['sha256_before'];entries+=1
 generated.extend(x for x in q['uncredited_dependencies']if '/tmp/me1-build/t3396/'in x['path'])
assert len(set(vk_headers.values()))==1
link=json.loads((O/'link.json').read_text());assert all(h(x['path'])==x['sha256']for x in link['inputs']);assert h(O/'replay-coherent')==link['binary_sha256']
for x in d['objects']:assert x['old_object']not in link['command']and link['command'].count(x['path'])==1
# The debugger-sensitive base record is present in two actual compiles.
layouts={}
for name in ['video_core__renderer_vulkan__vk_common.cpp','aux__readback']:
 text=(O/(name+'.log')).read_text();parts=re.split(r'\*\*\* Dumping AST Record Layout',text);parts=[p for p in parts if re.search(r'^\s*0 \| class vk::detail::DispatchLoaderBase\s*$',p,re.M)];assert len(parts)==1;s=parts[0];assert '[sizeof=16,'in s and 'vkHeaderVersion'in s and 'm_valid'in s;layouts[name]=s
(O/'dispatcher-layouts.txt').write_text(json.dumps(layouts,indent=2))
old=R/'out/t3392/replay-coherent';sizes={}
for name,path in [('old',old),('new',O/'replay-coherent')]:
 out=subprocess.check_output(['nm','-SC',str(path)],text=True);line=next(x for x in out.splitlines()if x.endswith(' vk::detail::defaultDispatchLoaderDynamic'));sizes[name]=int(line.split()[1],16)
assert sizes['new']==sizes['old']+16
run=json.loads((O/'run.json').read_text());hist=json.loads((R/'out/t2765/result.json').read_text());assert h(hist['command'][0])==hist['binary_sha256']==run['historical_binary_sha256'];assert h(hist['command'][1])==hist['capture_sha256']==run['capture_sha256'];assert h(O/'replay-coherent')==run['binary_sha256'];err=(O/'replay.stderr').read_text(errors='replace');out=(O/'replay.stdout').read_text(errors='replace');assert 'd.getVkHeaderVersion() == VK_HEADER_VERSION'not in err and 'free(): invalid pointer'not in err
assert 'T8B_NATIVE PNG='in err,'Need proof copyImageToBuffer returned, not merely missing failure';assert 'unmapped_destination kind=EOP'in err
# Assert text remains in the binary; the fix cannot remove Vulkan-Hpp checks.
binary=(O/'replay-coherent').read_bytes();assert b'd.getVkHeaderVersion() == VK_HEADER_VERSION'in binary
images=[]
for p in Path(run['cwd']).glob('*.png'):
 if p.stat().st_mtime>=(O/'replay.stderr').stat().st_mtime-run['elapsed_s']-2:
  for ext in ['.png','.rgba','.json']:
   f=p.with_suffix(ext)
   if f.exists():dest=O/f.name;assert not dest.exists();shutil.move(f,dest)
for dest in O.iterdir():
 if dest.suffix in ['.png','.rgba'] or dest.name=='present-0.json':images.append(dict(path=str(dest),sha256=h(dest),bytes=dest.stat().st_size))
for name in ['replay.stdout','replay.stderr']:
 with gzip.GzipFile(filename=str(O/(name+'.gz')),mode='wb',mtime=0)as z:z.write((O/name).read_bytes())
licenses=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/LICENSE.md');shutil.copyfile(licenses,O/'Vulkan-Headers-LICENSE.md')
result=dict(task='T3396',status='VULKAN_HEADER_ASSERT_PASSED_NOT_R0_PASS',base=d['base'],upstream=d['upstream'],vulkan_commit=d['vulkan'],vulkan_header_version=330,rebuilt_objects=64,git_entries_verified=entries,unique_git_blobs=len(blobs),common_vulkan_hpp_sha256=next(iter(vk_headers.values())),dispatcher_storage_bytes=sizes,debug_base_bytes=16,run=run,images=images,assertions_retained=True,eop_errors_retained=True,initialization=['vk_common.cpp stores defaultDispatchLoaderDynamic','vk_platform.cpp initializes vkGetInstanceProcAddr and instance','vk_instance.cpp initializes device'],root_cause='Vulkan-Headers 330 on both sides; NDEBUG removed 16 bytes of DispatchLoaderBase from the dispatcher storage and renderer while auxiliary readback retained those fields',attribution=dict(project='Khronos Vulkan-Headers / Vulkan-Hpp',license='See retained Vulkan-Headers-LICENSE.md and upstream file notices'),artifacts={x.name:h(x)for x in [O/'build_run.py',O/'verify.py',O/'objects.json',O/'link.json',O/'run.json',O/'dispatcher-layouts.txt']},uncredited_generated_header_occurrences=generated,limits=['No production or NRO changed','Unchanged link inputs retained by hash without global source-to-object accreditation','Existing T2106 memory-header method and Linux command shim retained as generated dependencies, not Git-blob credited','Historical auxiliary inputs frozen byte-for-byte, not attributed to F4 sources','No F4 equivalence or versioned resources; no R0 PASS'],finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),disk_free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS 64 Vulkan consumers, debug dispatcher, assertion retained and passed; R0 pending',sizes,run['rc'])
