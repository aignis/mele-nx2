#!/usr/bin/env python3
"""Use the QEMU-tested variant reader before production f952 translation."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();s=a.source.read_text();marker='#include "video_core/renderer_vulkan/vk_shader_util.h"';assert s.count(marker) in (1,2);s=s.replace(marker,marker+'\n#include "t245_shader_variant.h"')
log='''    LOG_INFO(Render_Vulkan, "Compiling {} shader {:#x} {}", info.stage, info.pgm_hash,
             perm_idx != 0 ? "(permutation)" : "");''';assert s.count(log) in (1,2);s=s.replace(log,'')
old='''    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);
    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);''';assert s.count(old) in (1,2)
new='''    std::vector<u32> spv;
    if (!T245::TryLoad(info,runtime_info,profile,code,perm_idx,binding,spv)) {
'''+log+'''
        const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);
        spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);
    }''';s=s.replace(old,new);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(s)
