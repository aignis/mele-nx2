#!/usr/bin/env python3
"""DMA content regression; isolated overlay copies and real host renderer components."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib,importlib.util,json,os
from pathlib import Path
import re,shutil,subprocess,sys
PROJECT=Path(__file__).resolve().parents[1]
BASE=Path.home()/'e1-gc-functional-final-20261124'
BUILD=Path.home()/'e3-t5-f952-20261123/build'
def load(p):return json.loads(Path(p).read_text())
def save(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path)
 parser.add_argument('--resume',action='store_true');parser.add_argument('--run-only',action='store_true')
 args=parser.parse_args();root=args.output.resolve();assert root.is_relative_to(Path.home()) and root!=BASE
 if not args.resume and not args.run_only:root.mkdir(exist_ok=False)
 commands=load(root/'commands.json') if (root/'commands.json').exists() else []
 def run(cmd,name,cwd=BUILD,env=None,expected=0):
  p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=dict(os.environ,**(env or {})),capture_output=True,text=True,timeout=300)
  (root/(name+'.log')).write_text(p.stdout+p.stderr)
  commands.append({'command':[str(x) for x in cmd],'cwd':str(cwd),'environment':env or {},'exit':p.returncode,'expected':expected})
  save(root/'commands.json',commands)
  if p.returncode!=expected:raise RuntimeError(f'{name}: exit {p.returncode}, expected {expected}')
  return p.stdout+p.stderr
 assert sha(BASE/'native/positive')=='232bddac1fca23b8a3329b4955a792e50e6c5998a97a726f67746b612f0564ff'
 if not args.run_only:
  if not args.resume:
   for directory in ['include','src','native/src']:shutil.copytree(BASE/directory,root/directory)
   raster=root/'src/video_core/renderer_vulkan/vk_rasterizer.cpp'
   spec=importlib.util.spec_from_file_location('g4',PROJECT/'scripts/t8_gc_g4_overlay.py')
   g4=importlib.util.module_from_spec(spec);spec.loader.exec_module(g4)
   pre,cond,branch,original=g4._unwrap(raster.read_text())
   branch+=(PROJECT/'tests/t8_gc_dma_entry.inc').read_text()+'\n'
   raster.write_text(g4._rewrap(pre,cond,branch,original))
   header=root/'include/video_core/renderer_vulkan/vk_rasterizer.h'
   s=header.read_text();assert s.count('class Rasterizer {')==1
   header.write_text(s.replace('class Rasterizer {','class Rasterizer {\n    friend void T8TestDispatchDma(Rasterizer&, const Pipeline*, u32);',1))
  else:
   raster=root/'src/video_core/renderer_vulkan/vk_rasterizer.cpp'
   text=raster.read_text();entry=(PROJECT/'tests/t8_gc_dma_entry.inc').read_text()
   if entry not in text:
    legacy=subprocess.check_output(['git','show','25d46809:tests/t8_gc_dma_entry.inc'],cwd=PROJECT,text=True)
    assert text.count(legacy)==1,'unknown test entry in resume bank'
    raster.write_text(text.replace(legacy,entry,1))
  jobs=[]
  (root/'native/objects').mkdir(parents=True,exist_ok=True)
  for row in load(BASE/'compile-results.json'):
   cmd=[x.replace(str(BASE),str(root)) for x in row['command']]
   if row['label']=='functional-test':
    cmd=[str(PROJECT/'tests/t8_gc_dma_content.cpp') if x==str(PROJECT/'tests/t8_gc_functional_regressions.cpp') else x for x in cmd]
   if row['label']=='video_core/renderer_vulkan/vk_rasterizer.cpp':cmd[1:1]=['-I'+str(PROJECT/'tests')]
   jobs.append((row['label'],cmd))
  # The class friend declaration has no layout change, but rebuild the complete
  # prior 25-TU buffer/rasterizer include closure and all three custom consumers.
  headers=hashlib.sha256(b''.join(p.read_bytes() for p in sorted((root/'include').rglob('*')) if p.is_file())).hexdigest()
  def compile_one(job):
   label,cmd=job;out=Path(cmd[cmd.index('-o')+1]);source=cmd[max(i for i,x in enumerate(cmd) if x=='-c')+1]
   dependency = sha(PROJECT/'tests/t8_gc_dma_window.h') if label in ('functional-test','video_core/renderer_vulkan/vk_rasterizer.cpp') else ''
   digest=hashlib.sha256((json.dumps(cmd)+headers+sha(source)+sha(PROJECT/'tests/t8_gc_dma_write_glsl.inc')+dependency).encode()).hexdigest()
   stamp=Path(str(out)+'.sha')
   if args.resume and out.exists() and stamp.exists() and stamp.read_text()==digest:rc=0;cached=True
   else:
    p=subprocess.run(cmd,cwd=BUILD,capture_output=True,text=True);rc=p.returncode;cached=False
    (root/('compile-'+label.replace('/','__')+'.log')).write_text(p.stdout+p.stderr)
    if rc==0:stamp.write_text(digest)
   return {'label':label,'command':cmd,'exit':rc,'cached':cached,'sha256':sha(out) if not rc else None}
  with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(compile_one,jobs))
  save(root/'compile-results.json',results)
  assert all(not r['exit'] for r in results),[r['label'] for r in results if r['exit']]
  link=[x.replace(str(BASE),str(root)) for x in load(BASE/'positive-link-command.json')]
  run(link,'link-positive');save(root/'positive-link-command.json',link)
  source=root/'src/video_core/buffer_cache/buffer_cache.cpp';text=source.read_text()
  anchor='    new_buffer.dma_exposed = new_buffer.dma_exposed || overlap.dma_exposed;\n'
  assert text.count(anchor)==1
  negative=root/'no-dma-propagation.cpp';negative.write_text(text.replace(anchor,'',1))
  cmd=list(next(cmd for label,cmd in jobs if label=='video_core/buffer_cache/buffer_cache.cpp'))
  positive_obj=cmd[cmd.index('-o')+1];negative_obj=root/'native/no-dma-propagation.o'
  cmd[cmd.index('-c')+1]=str(negative);cmd[cmd.index('-o')+1]=str(negative_obj)
  run(cmd,'compile-negative');negative_link=[str(negative_obj) if x==positive_obj else x for x in link]
  negative_link[negative_link.index('-o')+1]=str(root/'native/no-dma-propagation')
  negative_link=[x.replace('g3-link.map','negative.map').replace('final-link.d','negative.d') for x in negative_link]
  run(negative_link,'link-negative')
 layer=Path.home()/'e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr'
 result=[]
 for binary,code in [('positive',0),('no-dma-propagation',1)]:
  cwd=root/'run'/binary;(cwd/'user-data').mkdir(parents=True,exist_ok=True)
  env={'VK_INSTANCE_LAYERS':'VK_LAYER_KHRONOS_validation','VK_LAYER_PATH':str(layer/'share/vulkan/explicit_layer.d'),
   'VK_ICD_FILENAMES':'/usr/share/vulkan/icd.d/lvp_icd.json',
   'LD_LIBRARY_PATH':str(layer/'lib/x86_64-linux-gnu')+':'+os.environ.get('LD_LIBRARY_PATH',''),
   'XDG_DATA_HOME':str(cwd/'user-data'),'SDL_AUDIO_DRIVER':'dummy','SDL_VIDEODRIVER':'x11','LP_NUM_THREADS':'1','T8_FORCE_BUFFER_GC':'1'}
  try:
   log=run(['xvfb-run','-a','-e',cwd/'xvfb.log','-s','-screen 0 1280x720x24 -extension GLX',root/'native'/binary,'dma'],'run-'+binary,cwd,env,code)
  except RuntimeError:
   text=(root/('run-'+binary+'.log')).read_text()
   if binary=='positive' and 'productive full BDA descriptor exceeds maxStorageBufferRange' in text:
    block={'status':'BLOCKED','phase':'productive BDA descriptor preflight',
     'required_descriptor_bytes':536870912,'maxStorageBufferRange':int(re.search(r'maxStorageBufferRange=(\d+)',text)[1]),
     'gpu_content_write_executed':False,'negative_sensitivity_verified':False,
     'device':re.search(r'T8_DMA_DEVICE (.*)',text)[1],
     'binary':str(root/'native/positive'),'binary_sha256':sha(root/'native/positive'),
     'program_exit':1,'recipe_exit':2,
     'validation_vuids':sorted(set(re.findall(r'VUID-[A-Za-z0-9-]+',text))),
     'scope':'No DMA content/JoinOverlap/OnSubmit regression result is claimed.'}
    save(root/'first-block.json',block);print(json.dumps(block,indent=2));return 2
   raise
  window=re.search(r'T8_DMA_WINDOW descriptor_offset=(\d+) descriptor_bytes=(\d+) backing_bytes=(\d+) guest_begin=(\d+) guest_end=(\d+) arena_begin=(\d+) arena_end=(\d+) shader_begin=(\d+) shader_end=(\d+) max_storage=(\d+)',log)
  assert window,'missing effective descriptor window evidence'
  w=list(map(int,window.groups()))
  assert w[0]==0 and w[1]==65536 and w[2]==536870912 and w[3]==0 and w[4]==134217728
  assert w[3]<=w[5]<w[6]<=w[4] and w[5]<=w[7]<w[8]<=w[6] and w[1]<=w[9]
  marker='T8_DMA_CONTENT_PASS' if not code else 'DMA content and replacement must survive JoinOverlap plus OnSubmit GC'
  assert marker in log,'did not reach content assertion'
  before=re.search(r'T8_DMA_BEFORE_JOIN bytes=(\d+) expected_diff=(\d+) guest_diff=(\d+) dma_exposed=(\d+)',log)
  after=re.search(r'T8_DMA_AFTER_GC inherited=(\d+) survived=(\d+) prefix_bytes=(\d+) prefix_diff=(\d+) dma_bytes=(\d+) dma_diff=(\d+) suffix_bytes=(\d+) suffix_diff=(\d+)',log)
  assert before and int(before[2])==0 and int(before[3])>0 and before[4]=='1'
  assert after
  if not code:assert after[1]=='1' and after[2]=='1' and all(after[i]=='0' for i in (4,6,8))
  else:assert after[1]=='0' and after[2]=='0' and int(after[6])>0 and after[4]=='0' and after[8]=='0'
  vuids=sorted(set(re.findall(r'VUID-[A-Za-z0-9-]+',log)));new=[v for v in vuids if v!='VUID-VkDeviceCreateInfo-pNext-pNext']
  assert not new,new
  result.append({'binary':binary,'exit':code,'before':[int(x) for x in before.groups()],
    'after':[int(x) for x in after.groups()],'window':w,'device':re.search(r'T8_DMA_DEVICE (.*)',log)[1],
    'vuids':vuids,'new_vuids':new,'binary_sha256':sha(root/'native'/binary)})
 save(root/'results.json',{'pass':True,'runs':result,'scope':'lavapipe + real VMA; test-only 64 KiB BDA descriptor window covers entire case arena; productive uses_dma/JoinOverlap/OnSubmit; no full production descriptor or GCN translation claim'})
 print(json.dumps(result,indent=2))
if __name__=='__main__':sys.exit(main())
