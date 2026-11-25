from pathlib import Path
import json,subprocess,sys,os,hashlib,shutil,re
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);prior=Path('/home/icasula/e1-t65-evidence/vulkan-published');t37=Path('/home/icasula/e3-t37-readback-20261125b');up=Path('/home/icasula/e3-t5-f952-20261123/upstream');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,name,cwd=None,env=None):
 if len(sys.argv)>2 and name in ['liverpool-build','rasterizer-build']:
  reuse=Path(sys.argv[2]);relative=Path(cmd[-3]).relative_to(o/'overlay');assert Path(cmd[-3]).read_bytes()==(reuse/'overlay'/relative).read_bytes()
  for h in (o/'overlay/include').rglob('*'):
   if h.is_file():assert h.read_bytes()==(reuse/'overlay/include'/h.relative_to(o/'overlay/include')).read_bytes()
  source=reuse/(name.replace('-build','')+'.o');shutil.copyfile(source,cmd[-1]);rows.append(dict(name=name,command=['copy-verified-object',str(source),str(cmd[-1])],rebuild_command=list(map(str,cmd)),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),rc=0));(o/'commands.json').write_text(json.dumps(rows,indent=2));print(name,'reused-identical',flush=True);return
 p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=240);(o/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(name=name,command=list(map(str,cmd)),cwd=str(cwd),rc=p.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2));print(name,p.returncode,flush=True);assert not p.returncode,(p.stdout+p.stderr)[-6000:]
run(['python3','-B',r/'scripts/t81_cp_dma_overlay.py',t37,up,o/'t81',t37/'pc-inc/video_core/renderer_vulkan/vk_rasterizer.h'],'t81')
run(['python3','-B',r/'scripts/t85_cp_completion_overlay.py',o/'t81',up/'src/video_core/amdgpu/pm4_cmds.h',o/'t85'],'overlay')
run(['python3','-B',r/'scripts/t86_cp_write_data_overlay.py',o/'t85',o/'t86'],'write-data-overlay')
run(['python3','-B',r/'scripts/t91_asc_read_ptr_overlay.py',o/'t86',o/'t91'],'read-ptr-overlay')
run(['python3','-B',r/'scripts/t93_asc_create_overlay.py',o/'t91',up,t37/'pc-inc/video_core/amdgpu/liverpool.h',o/'t93'],'create-overlay')
run(['python3','-B',r/'scripts/t95_asc_import_overlay.py',o/'t93',o/'overlay'],'import-overlay')
(o/'env_prefix.h').write_bytes((t37/'native/src/env_prefix.h').read_bytes())
extra=['-I'+str(o/'overlay/include'),'-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/bare'),'-I'+str(r/'renderer/switch_videocore/include'),'-DLIFT_GENERATION_PAUSE','-DLIFT_SYNC_CHECKS','-DT81_DMA_TEST','-DT85_COMPLETION_TEST','-DT86_WRITE_DATA_TEST','-DT91_READ_PTR_TEST','-DT93_CREATE_TEST','-DLIFT_VC_ASC_IMPORTS','-DLIFT_VIDEOCORE','-DT95_IMPORT_TEST']
cmd=next(x['command'] for x in old if x['name']=='bank-build');cmd=[cmd[0],*extra,*cmd[1:-4],'-c',str(r/'tests/t95_asc_import_route/bank.cpp'),'-o',str(o/'bank.o')];cmd[1:1]=['-I'+str(o),'-I'+str(r/'renderer/switch_videocore/abi')];run(cmd,'bank-build')
t37rows=json.loads((t37/'commands.json').read_text())
for name,rel in [('liverpool','amdgpu/liverpool.cpp'),('rasterizer','renderer_vulkan/vk_rasterizer.cpp')]:
 cmd=next(x['command'] for x in t37rows if x['command'][0]=='/usr/bin/clang++-19' and '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith('/'+rel));cmd=[cmd[0],*extra,*cmd[1:-4],'-c',str(o/'overlay/src/video_core'/rel),'-o',str(o/(name+'.o'))];run(cmd,name+'-build')
entry=next(x for x in json.loads((o/'commands.json').read_text()) if x['name']=='liverpool-build');cmd=entry.get('rebuild_command',entry['command']);cmd=cmd.copy();cmd.insert(1,'-I'+str(up/'src/core/libraries/gnmdriver'));cmd[-3]=str(o/'overlay/src/core/libraries/gnmdriver/gnmdriver.cpp');cmd[-1]=str(o/'gnmdriver.o');run(cmd,'gnmdriver-build')
import importlib.util
spec=importlib.util.spec_from_file_location('prepare',r/'tests/t65_generation_pause/prepare.py');prep=importlib.util.module_from_spec(spec);spec.loader.exec_module(prep)
(o/'libc.c').write_text(prep.libc((r/'runtime/bare/libc_shims.c').read_text(),False))
gnm=(r/'runtime/bare/gnm/gnm_driver.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../hle_service_locks.h"','#include "hle_service_locks.h"')
a=gnm.index('static int64_t sh(uint64_t op, void *blk) {');b=gnm.index('}',a)+1;gnm=gnm[:a]+'extern int64_t t95_semihosting(uint64_t,void*); static int64_t sh(uint64_t op,void*blk){return t95_semihosting(op,blk);}' + gnm[b:];gnm='extern unsigned long long t95_unused_clock(void);\n'+re.sub(r'__asm__ volatile\("mrs %0, (?:cntvct_el0|cntpct_el0|cntfrq_el0)" : "=r"\((\w+)\)\);',r'\1=t95_unused_clock();',gnm);(o/'gnm.c').write_text(gnm)

candidate=Path('/home/icasula/e2-integration-09-b5-2c0-oom');generated=candidate/'out/pd3-gen';metadata=candidate/'out/codex-imports/final'
flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DT65_VULKAN','-DLIFT_SYNC_CHECKS','-DLIFT_GENERATION_PAUSE','-DLIFT_VIDEOCORE','-DLIFT_VC_ASC_IMPORTS','-DT95_IMPORT_TEST','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/bare/gnm'),'-I'+str(r/'runtime/switch/source'),'-I'+str(metadata)]
objects=[]
for name,source in [('libc',o/'libc.c'),('gnm',o/'gnm.c'),('support',r/'tests/t95_asc_import_route/support.c'),('dispatch',r/'runtime/switch/source/lift_dispatch.c'),('bridge',r/'runtime/switch/source/lift_videocore_bridge.c'),('videoout',r/'runtime/switch/source/lift_videoout.c'),('equeue',r/'runtime/switch/source/lift_equeue.c'),('import_names',generated/'import_names.c'),('imports_gen',generated/'imports_gen.c'),('shims_gen',candidate/'out/lift-gen/shims_gen.c'),('import_map',metadata/'import_map.c'),('pause',r/'runtime/switch/source/lift_generation_pause.c')]:
 run(['clang-19',*flags,'-c',source,'-o',o/(name+'.o')],name+'-build');objects.append(str(o/(name+'.o')))
# Compile the exact candidate dispatcher as a negative route control, with its original fallback.
cmd=['clang-19',*[x for x in flags if x not in ['-DLIFT_VC_ASC_IMPORTS','-DT95_IMPORT_TEST']],'-c',candidate/'runtime/switch/source/lift_dispatch.c','-o',o/'dispatch-candidate.o'];run(cmd,'dispatch-candidate-build')
link=next(x for x in old if x['name']=='link');cmd=link['command'];replace={str(prior/'bank.o'):str(o/'bank.o'),str(prior/'pause.o'):str(o/'pause.o'),str(t37/'native/liverpool.o'):str(o/'liverpool.o'),str(t37/'native/rasterizer.o'):str(o/'rasterizer.o')};cmd=[replace.get(x,x) for x in cmd];cmd[cmd.index('-o')+1]=str(o/'bank');cmd=[str(o/'gnmdriver.o') if x.endswith('CMakeFiles/shadps4.dir/src/core/libraries/gnmdriver/gnmdriver.cpp.o') else x for x in cmd];remove={str(t37/'native/backend.o'),str(prior/'libc.o'),str(prior/'support.o'),str(o/'pause.o')};cmd=[x for x in cmd if x not in remove]+objects+['-Wl,--gc-sections'];run(cmd,'link',link['cwd']);candidate_cmd=[str(o/'dispatch-candidate.o') if x==str(o/'dispatch.o') else x for x in cmd];candidate_cmd[candidate_cmd.index('-o')+1]=str(o/'bank-candidate');run(candidate_cmd,'link-candidate',link['cwd'])
results=[]
for variant,mode in [('candidate','closed'),('fixed','active'),('fixed','closed')]:
 name=f'{variant}-{mode}';work=o/name;work.mkdir();(work/'data').mkdir();(work/'cache').mkdir();env={**os.environ,**next(x['environment'] for x in old if x['name']=='fixed-none'),'XDG_DATA_HOME':str(work/'data'),'XDG_CACHE_HOME':str(work/'cache')}
 run(['/usr/bin/xvfb-run','-a',o/('bank-candidate' if variant=='candidate' else 'bank'),variant,mode],name,work,env)
 if variant=='fixed':
  data=(work/'final.bin').read_bytes();assert data==(work/'expected.bin').read_bytes();result=dict(case=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),match=True)
 else:result=dict(case=name,negative_confirmed='NEGATIVE_CONFIRMED' in (o/(name+'.log')).read_text());assert result['negative_confirmed']
 results.append(result);(o/'results.json').write_text(json.dumps(results,indent=2))
