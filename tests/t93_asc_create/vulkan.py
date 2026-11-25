from pathlib import Path
import json,subprocess,sys,os,hashlib
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);prior=Path('/home/icasula/e1-t65-evidence/vulkan-published');t37=Path('/home/icasula/e3-t37-readback-20261125b');up=Path('/home/icasula/e3-t5-f952-20261123/upstream');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,name,cwd=None,env=None):
 p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=240);(o/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(name=name,command=list(map(str,cmd)),cwd=str(cwd),rc=p.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2));print(name,p.returncode,flush=True);assert not p.returncode,(p.stdout+p.stderr)[-6000:]
run(['python3','-B',r/'scripts/t81_cp_dma_overlay.py',t37,up,o/'t81',t37/'pc-inc/video_core/renderer_vulkan/vk_rasterizer.h'],'t81')
run(['python3','-B',r/'scripts/t85_cp_completion_overlay.py',o/'t81',up/'src/video_core/amdgpu/pm4_cmds.h',o/'t85'],'overlay')
run(['python3','-B',r/'scripts/t86_cp_write_data_overlay.py',o/'t85',o/'t86'],'write-data-overlay')
run(['python3','-B',r/'scripts/t91_asc_read_ptr_overlay.py',o/'t86',o/'t91'],'read-ptr-overlay')
run(['python3','-B',r/'scripts/t93_asc_create_overlay.py',o/'t91',up,t37/'pc-inc/video_core/amdgpu/liverpool.h',o/'overlay'],'create-overlay')
run(['python3','-B',r/'tests/t93_asc_create/extract.py',r,up,o,o/'overlay/src/core/libraries/gnmdriver/gnmdriver.cpp'],'extract')
(o/'env_prefix.h').write_text((t37/'native/src/env_prefix.h').read_text().replace('namespace {','extern std::unique_ptr<AmdGpu::Liverpool> liverpool;\nnamespace {',1).replace('std::unique_ptr<AmdGpu::Liverpool> gpu;','std::unique_ptr<AmdGpu::Liverpool>& gpu{::liverpool};'))
extra=['-I'+str(o/'overlay/include'),'-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/bare'),'-I'+str(r/'renderer/switch_videocore/include'),'-DLIFT_GENERATION_PAUSE','-DLIFT_SYNC_CHECKS','-DT81_DMA_TEST','-DT85_COMPLETION_TEST','-DT86_WRITE_DATA_TEST','-DT91_READ_PTR_TEST','-DT93_CREATE_TEST']
cmd=next(x['command'] for x in old if x['name']=='bank-build');cmd=[cmd[0],*extra,*cmd[1:-4],'-c',str(r/'tests/t93_asc_create/bank.cpp'),'-o',str(o/'bank.o')];cmd.insert(1,'-I'+str(o));run(cmd,'bank-build')
t37rows=json.loads((t37/'commands.json').read_text())
for name,rel in [('liverpool','amdgpu/liverpool.cpp'),('rasterizer','renderer_vulkan/vk_rasterizer.cpp')]:
 cmd=next(x['command'] for x in t37rows if x['command'][0]=='/usr/bin/clang++-19' and '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith('/'+rel));cmd=[cmd[0],*extra,*cmd[1:-4],'-c',str(o/'overlay/src/video_core'/rel),'-o',str(o/(name+'.o'))];run(cmd,name+'-build')
cmd=next(x['command'] for x in json.loads((o/'commands.json').read_text()) if x['name']=='liverpool-build');cmd=cmd.copy();cmd.insert(1,'-I'+str(up/'src/core/libraries/gnmdriver'));cmd[-3]=str(o/'overlay/src/core/libraries/gnmdriver/gnmdriver.cpp');cmd[-1]=str(o/'gnmdriver.o');run(cmd,'gnmdriver-build')
cmd=cmd.copy();cmd[-3]=str(up/'src/core/libraries/gnmdriver/gnmdriver.cpp');cmd[-1]=str(o/'gnmdriver-original.o');run(cmd,'gnmdriver-original-build')
cmd=next(x['command'] for x in old if x['name']=='pause-build');cmd[-3]=str(r/'runtime/switch/source/lift_generation_pause.c');cmd[-1]=str(o/'pause.o');run(cmd,'pause-build')
link=next(x for x in old if x['name']=='link');cmd=link['command'];replace={str(prior/'bank.o'):str(o/'bank.o'),str(prior/'pause.o'):str(o/'pause.o'),str(t37/'native/liverpool.o'):str(o/'liverpool.o'),str(t37/'native/rasterizer.o'):str(o/'rasterizer.o')};cmd=[replace.get(x,x) for x in cmd];cmd[cmd.index('-o')+1]=str(o/'bank');original_link=[str(o/'gnmdriver-original.o') if x.endswith('CMakeFiles/shadps4.dir/src/core/libraries/gnmdriver/gnmdriver.cpp.o') else x for x in cmd];original_link[original_link.index('-o')+1]=str(o/'bank-original');run(original_link,'link-original',link['cwd']);cmd=[str(o/'gnmdriver.o') if x.endswith('CMakeFiles/shadps4.dir/src/core/libraries/gnmdriver/gnmdriver.cpp.o') else x for x in cmd];assert str(o/'gnmdriver.o') in cmd;run(cmd,'link',link['cwd'])
results=[]
for variant in ['original','fixed']:
 for mode in ['active','closed']:
  name=f'{variant}-{mode}';work=o/name;work.mkdir();(work/'data').mkdir();(work/'cache').mkdir();env={**os.environ,**next(x['environment'] for x in old if x['name']=='fixed-none'),'XDG_DATA_HOME':str(work/'data'),'XDG_CACHE_HOME':str(work/'cache')}
  run(['/usr/bin/xvfb-run','-a',o/('bank-original' if variant=='original' else 'bank'),variant,mode],name,work,env)
  if (work/'final.bin').exists():
   data=(work/'final.bin').read_bytes();assert data==(work/'expected.bin').read_bytes();result=dict(case=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),match=True)
  else:result=dict(case=name,negative_confirmed='NEGATIVE_CONFIRMED' in (o/(name+'.log')).read_text());assert variant=='original' and result['negative_confirmed']
  results.append(result);(o/'results.json').write_text(json.dumps(results,indent=2))
