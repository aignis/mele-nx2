#!/usr/bin/env python3
"""Capture a real native f952 compile request and its cross-stage binding chain."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=Path(__file__).resolve().parents[1];a.output.mkdir(exist_ok=True);m=json.loads(a.manifest.read_text());ranges=[]
for v in m['ranges']:
 start=max(0x400000,v['guest']);end=v['guest']+v['size']
 if end>start:ranges.append((start,end-start))
(a.output/'t241_ranges.inc').write_text(''.join('std::pair<uint64_t,uint64_t>{'+str(address)+'ULL,'+str(size)+'ULL},\n' for address,size in ranges))
commands=json.loads(Path('/home/icasula/e3-t171-bank/pc-commands.json').read_text());c=next(c.copy() for name,c in commands if name=='pipeline_cache');source=Path(c[c.index('-c')+1]);s=source.read_text();marker='#include "video_core/renderer_vulkan/vk_shader_util.h"';assert s.count(marker)==2;s=s.replace(marker,marker+'\n#include "t241_request_capture.h"')
old='    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);';assert s.count(old)==2;s=s.replace(old,'    const bool t241_capture=T241::Before(info,runtime_info,profile,code,perm_idx,binding);\n'+old)
old='    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);';assert s.count(old)==2;s=s.replace(old,old+'\n    T241::After(t241_capture,info,runtime_info,binding,spv);')
patched=a.output/'pipeline_cache.cpp';patched.write_text(s);c[c.index('-c')+1]=str(patched);c[c.index('-o')+1]=str(a.output/'pipeline_cache.o');c[1:1]=['-I'+str(r/'tools'),'-I'+str(a.output)]
with (a.output/'compile.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
link=commands[-1][1].copy();link=[str(a.output/'pipeline_cache.o') if x=='/home/icasula/e3-t171-bank/pipeline_cache.o' else x for x in link];link[link.index('-o')+1]=str(a.output/'replay')
with (a.output/'link.log').open('w') as f:subprocess.run(link,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(a.output/'commands.json').write_text(json.dumps([c,link],indent=2));print('request replay built')
