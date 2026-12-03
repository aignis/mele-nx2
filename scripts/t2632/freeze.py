"""Freeze this exact F4+R3 commit and emit all layout consumer recipes for E2.
Usage: prepare.py GIT_DIR COMMIT OUTPUT; optional --syntax executes targeted Switch checks.
"""
from pathlib import Path
import subprocess,sys,json,tarfile,io,hashlib,shutil,time
G=['git','--git-dir='+sys.argv[1]];commit=subprocess.check_output(G+['rev-parse',sys.argv[2]],text=True).strip()
o=Path(sys.argv[3]);o.mkdir(parents=True,exist_ok=True);w=o/'work';r=w/'source';r.mkdir(parents=True,exist_ok=True)
for path in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(path).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(r,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=r/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(r/'renderer/base133/base'/gp,p)
scan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/final-unit-results.json').read_text())['units']
wanted=sorted(x['member'] for x in scan if x['group']=='renderer' and any(p.endswith('vk_pipeline_common.h') for p in x['compiler_dependency_paths']))
old=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2611/recipe.json').read_text());known={x['unit']:x['command'] for x in old['units']};units=[]
for name in wanted:
 cmd=[v.replace('/mnt/v/masseffect/me1-sw2/out/t2611/work',str(w)) for v in known.get(name,known['src__video_core__texture_cache__texture_cache.cpp.o'])]
 if name not in known:
  filename=name.split('__')[-1][:-2];matches=sorted((r/'renderer/base133/layers').rglob(filename))
  src=matches[0] if matches else r/'renderer/base133/base'/name.removeprefix('src__').removesuffix('.o').replace('__','/')
  assert src.is_file(),src
  cmd[cmd.index('-c')+1]=str(src)
 for flag in ['-o','-MF']:
  cmd[cmd.index(flag)+1]=str(Path('/tmp/me1-build/t2628/objects')/(name+('.d' if flag=='-MF' else '')))
 units.append(dict(unit=name,command=cmd))
recipe=dict(task='T2628',source_repo=sys.argv[1].removesuffix('/.git'),source_commit=commit,baseline='506238816c9fae32768354fa0b1a5591f562cff0',units=units,composition=[
 'Use exact F4 187-member archive from out/121-memory-recovery-prepared; replace ALL listed layout consumers, never reuse R1/flip/V1 archive.',
 'Source shader/pipeline metadata remains F4; R3 changes are isolated, do not cherry-pick restoration hunks onto another layout.',
 'Generate compiler receipts with scripts/t1987/compile_with_receipt.py including internal headers; preserve external dependency hashes and partial inherited provenance.',
 'R3_TIMING defaults 1, use identical instrumentation for F4 control; compile ALL consumers with -DR3_TIMING=0 for disabled control.',
 'Before NRO upload: QEMU/check_nro/ISA/single review; functional graphics acceptance on Switch. No gain claimed.',
 'Console instrumentation needs persistent visible status/acknowledgment integration by E2 before physical measurement; current output is cumulative stderr only.'
],metrics=dict(classes=['direct (indexed included)','indirect draw invocation; subdraw count unavailable','direct dispatch','indirect dispatch'],microseconds='delta object_ns / delta emitted / 1000 for emitted commands; indirect draw denominator is invocations, not subdraws; wall_ns / calls includes skipped attempts; all these wall timers include waits',cp='delta cp_cpu_ns / delta cp_valid_frames / 1e6; same actual CPU tick source/flip intervals as F4 HUD; invalid first sample excluded',limits=['CP frame samples include residual work and are not ticket attribution','Counter loads are independent; windows need bounded endpoints','No p50/p95; no active CPU per object; no GPU timing added','live bytes includes plan only, excludes optional padding in Pipeline; report sizeof Pipeline on target','Instrumentation startup/timer empty overhead and visible status must be validated before physical measurement']),status='RECIPE_NOT_LINKED_NO_GAIN')
(o/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
# Verify every frozen source and internal header against the declared Git blob.
identity=[]
paths=sorted(p for p in (r/'renderer/base133').rglob('*') if p.is_file())
names=[p.relative_to(r).as_posix() for p in paths]
raw=subprocess.check_output(G+['cat-file','--batch'],input=('\n'.join(commit+':'+n for n in names)+'\n').encode())
pos=0
for p,gp in zip(paths,names):
 end=raw.index(b'\n',pos);header=raw[pos:end].split();assert header[1]==b'blob'
 size=int(header[2]);pos=end+1;blob=hashlib.sha256(raw[pos:pos+size]).hexdigest();pos+=size+1
 actual=hashlib.sha256(p.read_bytes()).hexdigest();assert actual==blob,gp
 identity.append(dict(path=gp,sha256=actual,blob_sha256=blob))
(o/'source-identity.json').write_text(json.dumps(dict(commit=commit,files=identity),indent=2))
print('Prepared',len(units),'consumers; frozen Git identity PASS',flush=True)
if '--syntax' in sys.argv:
 from concurrent.futures import ThreadPoolExecutor
 def syntax(u):
  cmd=u['command'].copy()
  for flag in ['-o','-MF']:
   i=cmd.index(flag);del cmd[i:i+2]
  if '-MD' in cmd:cmd.remove('-MD')
  cmd[cmd.index('-c')]='-fsyntax-only'
  start=time.time();p=subprocess.run(cmd,capture_output=True,text=True);(o/(u['unit']+'.syntax.log')).write_text(p.stdout+p.stderr)
  print('PASS' if p.returncode==0 else 'FAIL',u['unit'],flush=True)
  return dict(unit=u['unit'],command=cmd,returncode=p.returncode,seconds=time.time()-start)
 with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(syntax,units))
 (o/'syntax.json').write_text(json.dumps(dict(source_commit=commit,results=results),indent=2))
 assert all(x['returncode']==0 for x in results),'See per-unit syntax logs'
