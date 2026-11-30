#!/usr/bin/env python3
"""T1259 (retorno de publicaciones): exact104 native archive, three replacements.
Run in Ubuntu WSL. No LTO, CPU metrics, profiler changes, link, or deployment.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

BASE=Path('/home/icasula/e3-t964-graphics72-import/out/t964')
CONTROL=BASE/'libshadps4_videocore_sw2.a'
HASH='e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145'
PREFIX='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
HERE=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd, log=None, **kw):
    if log:
        with Path(log).open('w') as f: subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True,**kw)
    else: return subprocess.check_output(cmd,text=True,**kw)
def save(p,v): p.write_text(json.dumps(v,indent=2)+'\n')
def replace_once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--plan',type=Path,default=Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json'))
    args=ap.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    assert sha(CONTROL)==HASH
    runtime_commands=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1214-compose/runtime-commands.json').read_text())
    session_command=runtime_commands['lift_session.o']
    session_source=Path(session_command[session_command.index('-c')+1])
    session_text=session_source.read_text()
    # The 104 fatal entry invokes pf_switch_failure(): never use it for telemetry.
    # Reuse the exact durable sink through a separate CPU-only entry point.
    begin=session_text.index('int lift_session_fatal_write(')
    end=session_text.index('\nint lift_session_failure(',begin)
    cpu_entry=session_text[begin:end].replace('lift_session_fatal_write','lift_session_cpu_write').replace('pf_switch_failure();','')
    assert 'raw_record(fatal_fd' in cpu_entry and 'pf_' not in cpu_entry
    runtime_dir=out/'runtime';runtime_dir.mkdir(exist_ok=True)
    runtime_source=runtime_dir/'lift_session.c'
    runtime_source.write_text(session_text[:end]+'\n'+cpu_entry+session_text[end:])
    runtime_command=session_command.copy()
    runtime_command[runtime_command.index('-c')+1]=str(runtime_source)
    runtime_command[runtime_command.index('-o')+1]=str(runtime_dir/'lift_session.o')
    runtime_command[runtime_command.index('-MF')+1]=str(runtime_dir/'lift_session.o.d')
    run(runtime_command,runtime_dir/'compile.log')
    assert 'lift_session_cpu_write' in run([PREFIX+'nm',str(runtime_dir/'lift_session.o')])
    save(runtime_dir/'receipt.json',dict(source=str(session_source),source_sha256=sha(session_source),patched_sha256=sha(runtime_source),object_sha256=sha(runtime_dir/'lift_session.o'),command=runtime_command,change='additional CPU journal entry only; bypasses pf_switch_failure'))
    entries=json.loads(args.plan.read_text())
    selected=[x for x in entries if x['member'] in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o']]
    assert len(selected)==3
    native=out/'native';native.mkdir(exist_ok=True)
    run([PREFIX+'ar','x',str(CONTROL)],cwd=native)
    overlay=out/'source';overlay.mkdir(exist_ok=True)
    shutil.copyfile(HERE/'t1259_publication.h',overlay/'t1259_publication.h')
    receipt=[]
    for x in selected:
        member=x['member'];cmd=x['original_command'];src=Path(cmd[cmd.index('-c')+1]);s=src.read_text()
        # Prove exact recipes and effective includes still rebuild 104 bytes.
        baseline=out/('control-'+member); c=cmd.copy();c[c.index('-o')+1]=str(baseline);c[c.index('-MF')+1]=str(baseline)+'.d'
        run(c,out/(member+'.control.log'))
        assert sha(baseline)==sha(native/member)==x['native_sha256'],member
        if member=='backend.cpp.o':
            s=replace_once(s,'  next->gpu=std::make_unique<AmdGpu::Liverpool>();',
                '  T1259::Freeze("sdmc:/switch/me1-publication-return.cfg");\n  next->gpu=std::make_unique<AmdGpu::Liverpool>();')
        elif 'liverpool.cpp' in member:
            for capture in ['this, packet, gpu_rasterizer','this, packet, pipe_id, gpu_rasterizer']:
                s=replace_once(s,'scheduler.DeferPriorityOperation(['+capture+'] {',
                    'T1259::PostPublication(scheduler,[&]{rasterizer->Flush();},['+capture+'] {')
            for tail in ['                    });\n                    rasterizer->Flush();\n                } else {\n                    event_eop->SignalFence(',
                         '                });\n                rasterizer->Flush();\n            } else {\n                if (rasterizer) {']:
                s=replace_once(s,tail,tail.replace('rasterizer->Flush();','/* Flush and witness owned by PostPublication. */'))
        else:
            s=replace_once(s,'        T249::CallbackScope callback_scope;\n        op.callback();',
                '        T249::CallbackScope callback_scope;\n        if(T1259::enabled) T1259::Track(std::move(op.callback),op.gpu_tick)();\n        else op.callback();')
        s='#include "t1259_publication.h"\n'+s
        dst=overlay/src.name;dst.write_text(s)
        c=cmd.copy();c.insert(1,'-I'+str(overlay));c[c.index('-c')+1]=str(dst);c[c.index('-o')+1]=str(out/member);c[c.index('-MF')+1]=str(out/member)+'.d'
        run(c,out/(member+'.log'))
        elf=run([PREFIX+'readelf','-h',str(out/member)])
        assert 'AArch64' in elf and 'REL (Relocatable file)' in elf
        assert '.gnu.lto_' not in run([PREFIX+'readelf','-SW',str(out/member)])
        save(out/(member+'.json'),c)
        receipt.append(dict(member=member,baseline_sha256=sha(baseline),candidate_sha256=sha(out/member),source=str(src),source_sha256=sha(src),patched_sha256=sha(dst),command=c))
    archive=out/'libshadps4_videocore_sw2.a';shutil.copyfile(CONTROL,archive)
    run([PREFIX+'ar','rD',str(archive),*[str(out/x['member']) for x in selected]])
    run([PREFIX+'ranlib','-D',str(archive)])
    verify=out/'verify';verify.mkdir(exist_ok=True);run([PREFIX+'ar','x',str(archive)],cwd=verify)
    changed=[p.name for p in native.iterdir() if sha(p)!=sha(verify/p.name)]
    assert sorted(changed)==sorted(x['member'] for x in selected)
    save(out/'receipt.json',dict(task='T1259 (retorno de publicaciones)',control=str(CONTROL),control_sha256=HASH,archive=str(archive),archive_sha256=sha(archive),changed=changed,unchanged=183,objects=receipt,header_sha256=sha(overlay/'t1259_publication.h'),status='objects verified; composition and review pending'))
    print('PASS exact104 controls, three native Switch objects, 183 unchanged archive members')
if __name__=='__main__': main()
