"""Read-only source/resource audit and one unchanged replay; outputs hashes, never guest bytes."""
from pathlib import Path
import hashlib,json,subprocess,struct,re,os,time,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3403';O.mkdir(exist_ok=True);BASE='506238816c9fae32768354fa0b1a5591f562cff0'
def h(p):
 d=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):d.update(b)
 return d.hexdigest()
def blob(gp):
 p=subprocess.run(['git','-C',str(R),'show',BASE+':'+gp],capture_output=True);return hashlib.sha256(p.stdout).hexdigest()if p.returncode==0 else None
prior=json.loads((R/'out/t3396/receipt.json').read_text());run=prior['run'];cap=Path(run['command'][1]);assert h(cap)==run['capture_sha256'];ranges=[];subs=[]
with cap.open('rb')as f:
 magic0,magic1,version,ns,nr,reserved=struct.unpack('<6I',f.read(24));assert (magic0,magic1,version,reserved)==(0x4631454d,0x454d4152,1,0)
 subs=[struct.unpack('<4Q',f.read(32))for _ in range(ns)]
 for i in range(nr):
  a,n=struct.unpack('<2Q',f.read(16));off=f.tell();available=min(n,cap.stat().st_size-off);assert available>=0;ranges.append(dict(guest=a,declared_bytes=n,present_bytes=available,file_offset=off));f.seek(available,1)
 assert f.tell()==cap.stat().st_size
def covered(a,n):return any(a>=x['guest'] and a+n<=x['guest']+x['present_bytes']for x in ranges)
for d,nb,c,cb in subs:assert covered(d,nb)and (not cb or covered(c,cb))
err=(R/'out/t3396/replay.stderr').read_text();eop=[dict(address=int(a,16),bytes=int(n),captured=covered(int(a,16),int(n)))for a,n in re.findall(r'unmapped_destination kind=EOP address=(0x[0-9a-f]+) bytes=(\d+)',err)]
# Compare every freshly compiled selected source to the F4 source selection, rather than HEAD labels.
link=json.loads((R/'out/t3396/link.json').read_text());selected={x['path'] for x in link['inputs']};rows=[]
for task in ['t3396','t3392']:
 for x in json.loads((R/f'out/{task}/objects.json').read_text())['objects']:
  if x['path']not in selected:continue
  q=json.loads(Path(x['receipt']).read_text());src=q['sources'][0];name=x['name'];candidates=['renderer/base133/layers/01/'+Path(name).name,'renderer/base133/base/'+name]
  if name in ['video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_master_semaphore.cpp']:candidates.insert(0,'renderer/base133/layers/10/'+Path(name).name)
  expected=next(((p,v)for p in candidates if (v:=blob(p))is not None),None)
  rows.append(dict(name=name,object=x['path'],object_sha256=h(x['path']),source_repo=src['repo'],source_commit=src['commit'],source_path=src['git_path'],source_sha256=src['sha256_before'],expected_f4_source=expected,equals_f4_source=expected[1]==src['sha256_before']if expected else None,defines=[a for a in q['command']if a.startswith('-D')],receipt=x['receipt'],receipt_sha256=h(x['receipt'])))
(O/'source-options.json').write_text(json.dumps(rows,indent=2))
reference=json.loads((R/'out/t2610-v1/identity.json').read_text());(O/'reference-identity.json').write_text(json.dumps(reference,indent=2));archive=R/'out/t2181-f2/libvideocore-f2.a';assert h(archive)==reference['selected']['switch'][str(archive)]
# Freeze everything needed to identify the invocation, including dynamically loaded host libraries.
inputs=[dict(path=x['path'],sha256=h(x['path']),bytes=Path(x['path']).stat().st_size,scope=x['scope'])for x in link['inputs']];inputs.extend([dict(path=str(cap),sha256=h(cap),bytes=cap.stat().st_size,scope='local-only game capture; never upload'),dict(path=run['command'][0],sha256=h(run['command'][0]),bytes=Path(run['command'][0]).stat().st_size,scope='local-only replay executable; never upload')])
ldd=subprocess.check_output(['ldd',run['command'][0]],text=True);libs=sorted(set(re.findall(r'(/[^\s]+)',ldd)));inputs.extend(dict(path=p,sha256=h(p),bytes=Path(p).stat().st_size,scope='host shared library')for p in libs if Path(p).is_file())
configs=[]
for directory in [Path(run['cwd']),Path(run['environment_override']['XDG_DATA_HOME'])]:
 for p in directory.rglob('*'):
  if p.is_file()and p.suffix in ['.toml','.cfg','.ini']:configs.append(dict(path=str(p),sha256=h(p),bytes=p.stat().st_size))
manifest=dict(task='T3403',command=run['command'],cwd=run['cwd'],environment_override=run['environment_override'],effective_display_environment={k:os.environ.get(k)for k in ['DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','SDL_VIDEODRIVER','VK_ICD_FILENAMES','LP_NUM_THREADS']},inputs=inputs,configs=configs,reference_archive=dict(path=str(archive),sha256=h(archive)),capture=dict(version=version,submits=subs,ranges=ranges,total_present_bytes=sum(x['present_bytes']for x in ranges),truncated=any(x['declared_bytes']!=x['present_bytes']for x in ranges),eop_destinations=eop),limits=['Hash manifest preserves identification, not missing external bytes','No complete read/write consumption trace exists for all GPU/CPU resources','Snapshot v1 has no per-consumption resource versions','No F4 golden image paired with this capture established','Inherited source-to-object provenance remains partial'])
(O/'inputs.json').write_text(json.dumps(manifest,indent=2));env=dict(os.environ);env.update(run['environment_override']);t=time.time()
with (O/'replay.stdout').open('w')as out,(O/'replay.stderr').open('w')as err:
 p=subprocess.run(run['command'],cwd=run['cwd'],env=env,stdout=out,stderr=err,timeout=180)
images=[]
for suffix in ['png','rgba','json']:
 src=Path(run['cwd'])/('present-0.'+suffix);dest=O/src.name
 if src.exists():assert not dest.exists();shutil.move(src,dest);images.append(dict(path=str(dest),sha256=h(dest),bytes=dest.stat().st_size))
assert p.returncode==0 and 'T8B_NATIVE PNG='in (O/'replay.stderr').read_text();png=next(x for x in images if x['path'].endswith('.png'));oldpng=next(x for x in prior['images']if x['path'].endswith('.png'));same=png['sha256']==oldpng['sha256']
result=dict(task='T3403',status='REPRODUCIBLE_PRESENTATION_EQUIVALENCE_AND_RESOURCE_COMPLETENESS_NOT_ACCREDITED',rc=p.returncode,elapsed_s=time.time()-t,binary_sha256=h(run['command'][0]),capture_sha256=h(cap),png_byte_identical_to_T3396=same,images=images,source_rows=len(rows),same_f4_source=sum(x['equals_f4_source']is True for x in rows),different_f4_source=[x['name']for x in rows if x['equals_f4_source']is False],without_direct_f4_source=sum(x['equals_f4_source']is None for x in rows),eop_unmapped=len(eop),eop_outside_capture=sum(not x['captured']for x in eop),manifest_sha256=h(O/'inputs.json'),source_options_sha256=h(O/'source-options.json'),limits=manifest['limits'],conclusion='PNG/presentation success is real but not full F4 equivalence. Missing EOP backing invalidates completeness of guest memory side effects and synchronization; it does not erase the observed PNG. No proof all resource reads are captured, no temporal-resource or F4-22 PASS.',utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
