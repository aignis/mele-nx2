"""Build and seal control and async NROs from one immutable integration commit."""
import argparse,hashlib,json,shutil,subprocess,sys,time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent/'noncorpus'))
import object_cache
import configure


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
RENDERER_TIERS=('layers/01','layers/02','layers/03','layers/04','layers/05','layers/06','layers/08','layers/09','base','fallback-f952')
def header_shadowed(source_root,git_path):
 prefix='renderer/base133/'
 if not git_path.startswith(prefix):return False
 rest=git_path[len(prefix):]
 for idx,tier in enumerate(RENDERER_TIERS):
  if rest.startswith(tier+'/'):
   rel=rest[len(tier)+1:]
   return any((source_root/prefix/higher/rel).exists() for higher in RENDERER_TIERS[:idx])
 return False


def compute_base_commit(git,source_commit):
 """Return merge-base against integration/me1, falling back to source_commit if absent."""
 try:
  out=subprocess.check_output(git+['merge-base','integration/me1',source_commit],text=True,stderr=subprocess.DEVNULL).strip()
  return out or source_commit
 except subprocess.CalledProcessError:
  return source_commit


ALLOWED_VARIANTS=('control','async','async-mw','no-shader-import','diag-main-cpu','diag-f2','cp-prof','fixed-cores','bb-futex','region-mgr-lockfree','slot-vector-chunked','texcache-opt','fast-guest-ctx','draw-pipe-coherence','draw-pipe-eos','draw-pipe-eos-coherence','memcpy-coalesce','diag-memcpy-hist','eos-coherence-memcpy','inval-diag','inval-q4096','inval-q16384','tiler-pcache','late-pipelines','earlyflip-trace3','earlyflip-trace4','earlyflip-deferred','earlyflip-deferred-notrace','occl-hidden','occl-query','base-limpia','occl-upstream','ctrl-occl-upstream','ctrl-occl-nodrawpipe','occl-async','occl-noasync')


def parse_variants(raw):
 items=[x.strip() for x in raw.split(',') if x.strip()]
 assert items and all(x in ALLOWED_VARIANTS for x in items) and len(set(items))==len(items),f"invalid --variants (allowed: {', '.join(ALLOWED_VARIANTS)})"
 return items


def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--repo',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'))
 ap.add_argument('--commit',default='integration/me1')
 ap.add_argument('--build',type=Path,default=Path('/home/icasula/me1-build/t3622-r1'))
 ap.add_argument('--output',type=Path,required=True)
 ap.add_argument('--overlap-diagnostic',action='store_true')
 ap.add_argument('--present-trace',action='store_true',help='Add -DLIFT_PRESENT_TRACE=1 only to lift_videoout.c, lift_async_present.c, tile_manager.cpp, runtime_lift.c and backend.cpp')
 ap.add_argument('--early-flip',action='store_true',help='Add -DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=1 only to lift_videoout.c')
 ap.add_argument('--draw-pipe',dest='draw_pipe',action='store_true',default=True,help='Add -DT8_DRAW_PIPE=1 only to the 6 TUs that include vk_rasterizer.h (default: ON)')
 ap.add_argument('--no-draw-pipe',dest='draw_pipe',action='store_false',help='Disable -DT8_DRAW_PIPE=1')
 ap.add_argument('--fixed-cores',dest='fixed_cores',action='store_true',default=True,help='Add -DLIFT_EXPERIMENT_FIXED_CORES=1 only to lift_threads.c, lift_2c0.c and runtime_lift.c (default: ON)')
 ap.add_argument('--no-fixed-cores',dest='fixed_cores',action='store_false',help='Disable -DLIFT_EXPERIMENT_FIXED_CORES=1')
 ap.add_argument('--variants',default='control',help=f"Comma-separated variants (default: control; allowed: {', '.join(ALLOWED_VARIANTS)})")
 ap.add_argument('--jobs',type=int,default=12,help='Parallel ninja compile jobs (default: 12)')
 ap.add_argument('--allow-branch',action='store_true',help='Allow building a non-integration commit (e.g. candidate branch)')
 ap.add_argument('--task',default='T3682')
 ap.add_argument('--object-cache-dir',type=Path)
 ap.add_argument('--no-object-cache',action='store_true')
 ap.add_argument('--dry-run',action='store_true',help='Prepare and report cache hits/stale units without compiling or linking')
 a=ap.parse_args();assert a.jobs>=1,'--jobs must be >= 1';selected=parse_variants(a.variants);has_async='async' in selected;W=Path(__file__).resolve().parents[1];R=a.repo.resolve();B=a.build.resolve();O=a.output.resolve();HERE=W/'build/noncorpus';git=['git','--git-dir='+str(R/'.git')]
 cache_dir=None if a.no_object_cache else (a.object_cache_dir.resolve() if a.object_cache_dir else object_cache.default_object_cache_dir(B))
 expected_ref=a.commit if a.allow_branch else 'integration/me1'
 C=subprocess.check_output(git+['rev-parse',a.commit],text=True).strip()
 assert subprocess.check_output(git+['rev-parse',expected_ref],text=True).strip()==C,'integration commit required'
 assert not O.exists(),'output must be fresh; preserve prior attempts'
 assert shutil.disk_usage('/mnt/c').free>25*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
 O.mkdir(parents=True);start=time.monotonic();manifests={};builds={};commands=[]
 def run(cmd,log):
  commands.append(list(map(str,cmd)));save(O/'commands.json',commands)
  with Path(log).open('w') as f:p=subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT)
  assert p.returncode==0,(str(log),p.returncode)
 # Receipt validation includes generated inputs and transformation scripts. Reuse never
 # relies solely on timestamps or a manually copied historical selection.
 cache={}
 def digest(p):
  p=Path(p);s=p.stat();key=(str(p),s.st_size,s.st_mtime_ns)
  if key not in cache:cache[key]=sha(p)
  return cache[key]
 def valid(u):
  try:
   return object_cache.validate_receipt(load(u['receipt']),u['object'],u['command'],B,commit=C,header_shadowed_fn=header_shadowed,digest_fn=digest,transform_cmds=u.get('transform_commands'))
  except (OSError,KeyError,ValueError):return False
 for variant in selected:
  E=O/variant;E.mkdir()
  cfg_cmd=['python3',HERE/'configure.py','--repo',R,'--commit',C,'--build',B,'--evidence',E,'--variant',variant,'--prepare']
  if a.overlap_diagnostic:cfg_cmd.append('--overlap-diagnostic')
  if a.present_trace:cfg_cmd.append('--present-trace')
  if a.early_flip:cfg_cmd.append('--early-flip')
  if a.draw_pipe and variant not in ('base-limpia','occl-upstream','occl-async','occl-noasync','ctrl-occl-nodrawpipe'):cfg_cmd.append('--draw-pipe')
  cfg_cmd.append('--fixed-cores' if ((a.fixed_cores or variant=='fixed-cores') and variant not in ('base-limpia','occl-upstream','occl-async')) else '--no-fixed-cores')
  if a.no_object_cache:cfg_cmd.append('--no-object-cache')
  elif a.object_cache_dir:cfg_cmd+=['--object-cache-dir',cache_dir]
  run(cfg_cmd,E/'configure.log')
  m=load(E/'configured-inputs.json');assert m['source_commit']==C
  stale=[u for u in m['units'] if not valid(u)];t=time.monotonic()
  if not a.dry_run:
   if stale:run(['ninja','-d','keepdepfile','-C',B,f'-j{a.jobs}',*[u['object'] for u in stale]],E/'compile.log')
   assert all(valid(u) for u in m['units']),'invalid generated compile receipt'
   if cache_dir:
    for u in m['units']:
     if u.get('cache_bucket'):object_cache.store_cached_object(cache_dir,u['cache_bucket'],u['object'],u['receipt'],load(u['receipt']))
  builds[variant]=dict(compiled=[u['name'] for u in stale],reused=len(m['units'])-len(stale),seconds=time.monotonic()-t,dry_run=a.dry_run)
  save(E/'build-result.json',builds[variant]);manifests[variant]=m
  print(variant,'compiled',len(stale),'reused',builds[variant]['reused'],flush=True)
 fixed_cores_meta=a.fixed_cores or ('fixed-cores' in selected)
 shader_cache_key=configure.compute_shader_cache_key(B/'source')
 base_commit=compute_base_commit(git,C)
 if a.dry_run:
  save(O/'batch.json',dict(status='PASS_DRY_RUN',selected_variants=selected,source_commit=C,base_commit=base_commit,draw_pipe=a.draw_pipe,fixed_cores=fixed_cores_meta,shader_cache_key=shader_cache_key,variants={v:dict(variant=manifests[v]['variant']) for v in selected},builds=builds))
  print('PASS dry-run',C,flush=True)
  return
 differences=[]
 if has_async:
  assert 'control' in manifests,'async variant requires control in the same batch'
  control={u['name']:u for u in manifests['control']['units']}
  # Qualification: every coherent async source must match its Git blob at the
  # declared integration commit C. The T4058 async base is kept as an informative
  # reference only; it can never relax the check. Any mismatch aborts closed here,
  # before archive/compose, so no unqualified NRO can be produced.
  historic=load(R/'out/t3620/delivery.json');qualification=[]
  reference_commit='7049baee46c622d3a219bad6dd938242942316a0'
  for row in historic['objects']:
   name='lift_async_present_off.o' if row['object']=='lift_async_present_on.o' else row['object'];u=next(u for u in manifests['control']['units'] if u['name']==name)
   rec=load(R/'out/t3620'/(row['object']+'.receipt.json'))
   reference_blob=rec['sources'][0]['git_blob_sha256']
   try:
    reference_blob=hashlib.sha256(subprocess.check_output(git+['show',reference_commit+':'+u['source']])).hexdigest()
   except subprocess.CalledProcessError:
    pass
   commit_blob=hashlib.sha256(subprocess.check_output(git+['show',C+':'+u['source']])).hexdigest()
   assert u['source_sha256']==commit_blob,('source not from declared commit',u['source'])
   qualification.append(dict(role=row['object'],source=u['source'],sha256=u['source_sha256'],commit_blob_sha256=commit_blob,reference_blob_sha256=reference_blob,status='same_as_reference' if reference_blob==u['source_sha256'] else 'changed_since_reference',reference_commit=reference_commit,reference_receipt=str(R/'out/t3620'/(row['object']+'.receipt.json'))))
  save(O/'async-source-qualification.json',dict(reference_nro='60af5f78e93a05b709ae733bb102b13519fcaa948e8502048f4c1f481a145e9d',same_commit=C,units=qualification))
  on={u['name']:u for u in manifests['async']['units']}
  for name,u in control.items():
   other=manifests['async']['link_role_map'].get(name,name);v=on[other]
   if digest(u['object'])!=digest(v['object']) or u['command']!=v['command']:
    assert name=='lift_async_present_off.o' and other=='lift_async_present_on.o'
    assert u['source']==v['source'] and u['source_sha256']==v['source_sha256']
    def normalized(x):
     return [t for t in x['command'] if t not in [x['object'],x['depfile']] and not t.startswith('-DLIFT_EXPERIMENT_ASYNC_PRESENT=')]
    assert normalized(u)==normalized(v),'unexpected variant compiler option difference'
    differences.append(dict(control=name,async_role=other,control_sha256=digest(u['object']),async_sha256=digest(v['object']),source=u['source'],define=dict(control=0,async_value=1)))
  assert len(on)==len(control) and len(differences)==1,'async selection must change exactly one role'
 shared=O/'shared';shared.mkdir()
 run(['python3',HERE/'archive.py','--build',B,'--evidence',shared,'--manifest',O/selected[0]/'configured-inputs.json'],shared/'archive.log')
 archive=load(shared/'archive-receipt.json')
 for variant,m in manifests.items():
  units={u['name']:u for u in m['units']}
  if all(digest(units[member['member']]['object'])==member['sha256'] for member in archive['members']):
   save(O/variant/'archive-receipt.json',archive)
  else:
   for stale in (B/'archive-inputs',B/'libvideocore-source.a'):
    if stale.is_symlink() or stale.is_file():stale.unlink()
    elif stale.is_dir():shutil.rmtree(stale)
   E=O/variant
   run(['python3',HERE/'archive.py','--build',B,'--evidence',E,'--manifest',E/'configured-inputs.json'],E/'archive.log')
   v_archive=load(E/'archive-receipt.json')
   for member in v_archive['members']:assert digest(units[member['member']]['object'])==member['sha256']
 if has_async:
  diff=dict(status='PASS_ASYNC_ONLY_SELECTION_DELTA',source_commit=C,changed=differences,identical_units=len(control)-1,shared_archive_sha256=archive['sha256'],shared_archive_members=len(archive['members']),providers_sha256=digest(HERE/'providers.json'),corpus_sha256=digest(HERE/'corpus.json'),link_options_sha256=digest(HERE/'link.json'),inherited_limits='Experimental async admission risks and SDK/generated/Rust provenance limits retained; review/ISA/graphics pending')
  save(O/'selection-diff.json',diff)
 # Selected manifests (and bounded delta when async is selected) exist before clean link.
 for variant in selected:
  E=O/variant;outputs=Path('/mnt/v/masseffect/build')/a.task.lower()/O.name/variant
  run(['python3',HERE/'compose.py','--repo',R,'--worktree',W,'--evidence',E,'--outputs',outputs,'--commit',C,'--task',a.task],E/'compose.log')
  print('PASS link/check_nro',variant,load(E/'delivery.json')['sha256'],flush=True)
  run(['python3',HERE/'seal.py','--repo',R,'--worktree',W,'--evidence',E],O/(variant+'-seal.log'))
 assert subprocess.check_output(git+['rev-parse',expected_ref],text=True).strip()==C,'target ref changed during batch'
 deliveries={v:load(O/v/'delivery.json') for v in selected}
 batch_status='PASS_TWO_VARIANTS_LINK_CHECK_NRO_AND_SEALED_RECEIPTS' if has_async else f"PASS_{selected[0].upper().replace('-','_')}_ONLY_LINK_CHECK_NRO_AND_SEALED_RECEIPTS"
 batch_doc=dict(status=batch_status,selected_variants=selected,source_commit=C,base_commit=base_commit,draw_pipe=a.draw_pipe,fixed_cores=fixed_cores_meta,shader_cache_key=shader_cache_key,overlap_diagnostic=a.overlap_diagnostic,seconds=time.monotonic()-start,variants=deliveries,builds=builds,review_inputs={v:dict(path=str(O/v/'review-isa-inputs.json'),sha256=sha(O/v/'review-isa-inputs.json')) for v in deliveries},FTP=False,review='PENDING',ISA='PENDING')
 if has_async:
  batch_doc.update(selection_diff_sha256=sha(O/'selection-diff.json'),qualification_sha256=sha(O/'async-source-qualification.json'))
 save(O/'batch.json',batch_doc)
 build_outputs_root=Path('/mnt/v/masseffect/build')/a.task.lower()/O.name
 if build_outputs_root.is_dir():save(build_outputs_root/'batch.json',batch_doc)
 print('PASS one execution,',('two variants, one commit, async-only delta' if has_async else 'control-only variant, one commit'),C,flush=True)


if __name__=='__main__':main()
