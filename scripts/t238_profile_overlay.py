#!/usr/bin/env python3
"""Add an immutable native package to the production f952 flat-cache branch."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
s=a.source.read_text();split=s.index('\n#else\n// SPDX-FileCopyrightText',s.index('namespace Storage'))
x,rest=s[:split],s[split:];x='#include "t235_shader_package.h"\n'+x
old='    io_worker = std::jthread{ProcessIO};'
assert x.count(old)==1;x=x.replace(old,'    T235::Open(expected_profile,profile_size);\n'+old)
old='    return LoadVector(type, path, data);'
assert x.count(old)==2;x=x.replace(old,'    path.replace_extension(GetBlobFileExtension(type));\n    path=T235::Select(path);\n'+old)
a0=x.index('    for(const auto& entry:std::filesystem::directory_iterator{cache_path})');b=x.index('\n}\n',a0)
replacement='''    std::set<std::string> seen;
    const auto scan=[&](const std::filesystem::path& dir,bool imported) {
      if(dir.empty())return;
      for(const auto& entry:std::filesystem::directory_iterator{dir}) {
        const auto name=entry.path().filename().string();
        if(entry.path().extension().string()!=ext || (imported && !T235::files.contains(name)) || !seen.insert(name).second)continue;
        std::vector<unsigned char> data;
        if(T8::Cache::Read(entry.path(),data))func(std::move(data));
        else LOG_WARNING(Render,"Rejected cache identity/size/read: {}",entry.path().string());
      }
    };
    scan(T235::package,true);scan(cache_path,false);'''
x=x[:a0]+replacement+x[b:];
x=x.replace('    T235::Open(expected_profile,profile_size);','    T238::Capture(expected_profile,profile_size);\n    T235::Open(expected_profile,profile_size);')
x=x.replace('namespace Storage {','#include "t238_profile_capture.h"\nnamespace Storage {',1);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(x+rest)
