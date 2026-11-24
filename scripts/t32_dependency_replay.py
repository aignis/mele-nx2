#!/usr/bin/env python3
"""Diagnostic-only replay of 1686 and a deliberately premature-return control.
Uses generated sources/flags and unchanged objects from the frozen T27 bank.
No Switch archive/NRO is built and no production source is edited.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,json,os,re,subprocess,time

PROJECT=Path(__file__).resolve().parents[1]
BASE=Path('/home/icasula/e3-t27-submit-20261124f')

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--resume',action='store_true');args=parser.parse_args()
 root=args.output.resolve();assert root.is_relative_to(Path('/home/icasula')) and (not root.exists() or args.resume);root.mkdir(exist_ok=args.resume)
 cached=json.loads((root/'commands.json').read_text()) if args.resume else []
 commands=[]
 def write(path,text):
  if not path.exists() or path.read_text()!=text:path.write_text(text)
 def run(command,label,cwd=None,extra=None,expected=0,timeout=600):
  command=[str(x) for x in command];env=dict(os.environ);env.update(extra or {})
  if args.resume and label.startswith('compile-'):
   output=Path(command[command.index('-o')+1]);source=Path(command[command.index('-c')+1])
   previous=next((x for x in cached if x['label']==label and x['command']==command and x['exit']==0),None)
   if previous and output.exists() and source.stat().st_mtime_ns<=output.stat().st_mtime_ns:
    commands.append(dict(previous,cached=True));print(label,'cached',flush=True);return (root/(label+'.log')).read_text()
  start=time.monotonic();p=subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
  (root/(label+'.log')).write_text(p.stdout+p.stderr)
  commands.append(dict(label=label,command=command,cwd=str(cwd),environment=extra,exit=p.returncode,seconds=time.monotonic()-start));(root/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  print(label,p.returncode,flush=True);assert p.returncode==expected,(label,(p.stdout+p.stderr)[-2500:]);return p.stdout+p.stderr
 previous=json.loads((BASE/'commands.json').read_text())
 def compile_cmd(source,out,template_suffix):
  template=next(x['command'] for x in previous if '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith(template_suffix))
  return [*template[:template.index('-c')],'-c',str(source),'-o',str(out)]
 src=root/'src';src.mkdir(exist_ok=args.resume)
 liverpool=(BASE/'src/video_core/amdgpu/liverpool.cpp').read_text()
 liverpool='extern "C" void t32_arm_terminal_gate();\n'+liverpool
 needle='            const PM4ItOpcode opcode = header->type3.opcode;'
 trace=r"""
            if (opcode==PM4ItOpcode::EventWrite || opcode==PM4ItOpcode::EventWriteEos || opcode==PM4ItOpcode::EventWriteEop || opcode==PM4ItOpcode::WaitRegMem) {
                const auto* body=dcb.data()+1;u64 dst=0;u32 value=0;
                if(opcode==PM4ItOpcode::WaitRegMem){dst=(u64(body[2])<<32)|(body[1]&~3u);if(body[0]&16)std::memcpy(&value,reinterpret_cast<const void*>(dst),4);}
                else if(opcode==PM4ItOpcode::EventWrite){if(count>=3)dst=u64(body[1])|(u64(body[2])<<32);}
                else dst=u64(body[1])|(u64(body[2]&0xffff)<<32);
                std::fprintf(stderr,"T32_PACKET offset=%llx opcode=%x control=%x dst=%llx observed=%x pairs=%u\n",(unsigned long long)(reinterpret_cast<uintptr_t>(header)-base_addr),unsigned(opcode),body[0],(unsigned long long)dst,value,num_counter_pairs);
            }
"""
 assert liverpool.count(needle)==2;liverpool=liverpool.replace(needle,needle+trace)
 needle='                event_eop->SignalFence('
 assert liverpool.count(needle)==2
 liverpool=liverpool.replace(needle,'                if (reinterpret_cast<uintptr_t>(event_eop->Address<u64>())==0x40131020ULL) t32_arm_terminal_gate();\n'+needle)
 write(src/'liverpool.cpp',liverpool)
 raster=(BASE/'src/video_core/renderer_vulkan/vk_rasterizer.cpp').read_text();needle='        t27_guest_dependency = true;';assert needle in raster
 raster=raster.replace(needle,needle+'\n        std::fprintf(stderr,"T32_DMA shader_uses_dma=1\\n");')
 needle='    cmdbuf.bindPipeline(vk::PipelineBindPoint::eGraphics, pipeline->Handle());'
 assert needle in raster
 raster=raster.replace(needle,needle+'\n    std::fprintf(stderr,"T32_DRAW tick=%llu cb=%llx\\n",(unsigned long long)scheduler.CurrentTick(),(unsigned long long)std::bit_cast<u64>(VkCommandBuffer(cmdbuf)));')
 write(src/'rasterizer.cpp',raster)
 buffer=(BASE/'src/video_core/buffer_cache/buffer_cache.cpp').read_text();needle='    const auto [download, offset] = download_buffer.Map(total_size_bytes);';assert needle in buffer
 buffer=buffer.replace(needle,'    std::fprintf(stderr,"T32_READBACK buffer_guest=%llx bytes=%llu\\n",(unsigned long long)device_addr,(unsigned long long)total_size_bytes);\n'+needle)
 write(src/'buffer.cpp',buffer)
 texture=(BASE/'src/video_core/texture_cache/texture_cache.cpp').read_text();needle='    const auto [download, offset] = download_buffer.Map(download_size);';assert needle in texture
 texture=texture.replace(needle,'    std::fprintf(stderr,"T32_READBACK image_guest=%llx bytes=%u\\n",(unsigned long long)image.info.guest_address,download_size);\n'+needle)
 write(src/'texture.cpp',texture)
 fault=Path('/home/icasula/e3-t5-f952-20261123/upstream/src/video_core/buffer_cache/fault_manager.cpp').read_text()
 needle='            buffer_cache.FindBuffer(start, static_cast<u32>(end - start));';assert needle in fault
 fault=fault.replace(needle,'            std::fprintf(stderr,"T32_FAULT_CACHE_UPDATE begin=%llx end=%llx\\n",(unsigned long long)start,(unsigned long long)end);\n'+needle)
 write(src/'fault.cpp',fault)
 main_src=(BASE/'native/src/t27_main.cpp').read_text()
 main_src=main_src.replace('extern Frontend::WindowSDL* g_window;','extern Frontend::WindowSDL* g_window;\nextern "C" void t32_before_submit();\nextern "C" int t32_after_submit();')
 main_src=main_src.replace('  t27_queue_probe(cap.submits.front().dcb);','')
 needle='trace("submit_gfx",lift_vc_submit_gfx(&d,1,&c,1));';assert needle in main_src
 main_src=main_src.replace(needle,'t32_before_submit();'+needle+'if(t32_after_submit()){lift_vc_shutdown();::_exit(42);}')
 main_src=main_src.replace('t27_close_probe(cap.submits.front().dcb);','lift_vc_shutdown();')
 write(src/'main.cpp',main_src)
 items=[('liverpool','/amdgpu/liverpool.cpp'),('rasterizer','/renderer_vulkan/vk_rasterizer.cpp'),('buffer','/buffer_cache/buffer_cache.cpp'),('texture','/texture_cache/texture_cache.cpp'),('fault','/buffer_cache/fault_manager.cpp'),('main','/t27_main.cpp')]
 with ThreadPoolExecutor(max_workers=4) as pool:
  futures=[pool.submit(run,compile_cmd(src/(name+'.cpp'),root/(name+'.o'),suffix),'compile-'+name) for name,suffix in items]
  for future in futures:future.result()
 backend=(PROJECT/'renderer/switch_videocore/abi/backend.cpp').read_text()+(PROJECT/'tests/t32_dependencies/terminal_gate.inc').read_text()
 summary={}
 for mode in ['positive','negative']:
  text=backend
  if mode=='negative':
   needle=' if(!T8::AsyncSubmitEnabled() || guest_dependency){';assert text.count(needle)==1
   text=text.replace(needle,' guest_dependency=false; // deliberate negative: suppress the real dependency\n'+needle)
  source=src/(mode+'-backend.cpp');write(source,text)
  compile=compile_cmd(source,root/(mode+'-backend.o'),'/src/backend.cpp')
  if mode=='negative':compile.insert(1,'-DT32_NEGATIVE')
  run(compile,'compile-'+mode+'-backend')
  link=next(x['command'] for x in previous if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(BASE/'native/native-replay'))
  replacements={str(BASE/'native/main.o'):str(root/'main.o'),str(BASE/'native/backend.o'):str(root/(mode+'-backend.o'))}
  for name,_ in items:
   if name=='main':continue
   oldname={'fault':'fault_manager'}.get(name,name);replacements[str(BASE/'native'/(oldname+'.o'))]=str(root/(name+'.o'))
  command=[replacements.get(token,token) for token in link];command[command.index('-o')+1]=str(root/('replay-'+mode))
  assert all(str(root/(name+'.o')) in command for name,_ in items)
  run(command,'link-'+mode,cwd=Path('/home/icasula/e3-t5-f952-20261123/build'))
  rd=root/mode;rd.mkdir(exist_ok=args.resume);(rd/'user-data').mkdir(exist_ok=args.resume)
  extra=dict(SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',T27_ASYNC_SUBMIT='1',XDG_DATA_HOME=str(rd/'user-data'))
  log=run(['/usr/bin/xvfb-run','-a','-e',rd/'xvfb.log','-s','-screen 0 1280x720x24 -extension GLX',root/('replay-'+mode),'/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json','0x56420000'],mode,cwd=rd,extra=extra,expected=42 if mode=='negative' else 0,timeout=180)
  assert ('T32_NEGATIVE_DETECTED' if mode=='negative' else 'T32_POSITIVE producer_blocked=1') in log
  packets=re.findall(r'T32_PACKET offset=([0-9a-f]+) opcode=([0-9a-f]+) control=([0-9a-f]+) dst=([0-9a-f]+) observed=([0-9a-f]+) pairs=([0-9]+)',log)
  draws=re.findall(r'T32_DRAW tick=([0-9]+) cb=([0-9a-f]+)',log);gate=re.search(r'T32_GATE tick=([0-9]+) cb=([0-9a-f]+)',log)
  assert draws and gate and draws[-1]==gate.groups(),'gate did not retain the last real draw command buffer'
  summary[mode]=dict(exit_code=42 if mode=='negative' else 0,last_real_draw_and_gate=dict(tick=int(gate[1]),command_buffer=gate[2]),packets=len(packets),shader_dma=log.count('T32_DMA shader_uses_dma=1'),readbacks=log.count('T32_READBACK'),fault_cache_updates=log.count('T32_FAULT_CACHE_UPDATE'),binary_sha256=hashlib.sha256((root/('replay-'+mode)).read_bytes()).hexdigest())
 (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('T32_COMPLETE',flush=True)
if __name__=='__main__':main()
