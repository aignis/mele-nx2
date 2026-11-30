#!/usr/bin/env python3
"""Reproduce the exact 84/T964 archive with GCC LTO; run under WSL Ubuntu.

Stages: tools, plan, build. No NRO, renderer changes, or deployment.
The 85 already-native dependency members remain byte-identical.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess

PREFIX = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
BASE = Path('/home/icasula/e3-t964-graphics72-import/out/t964')
CONTROL = BASE / 'libshadps4_videocore_sw2.a'
CONTROL_HASH = 'e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145'
ROOTS = [BASE, Path('/home/icasula/e3-t881-graphics72/out/t881'),
         Path('/home/icasula/e2-t72-all-in-one/out/t72/library')]


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, value):
    Path(p).write_text(json.dumps(value, indent=2) + '\n')


def run(c, log=None, **kw):
    if log:
        with Path(log).open('w') as f:
            subprocess.run(c, stdout=f, stderr=subprocess.STDOUT, check=True, **kw)
        return ''
    return subprocess.check_output(c, text=True, **kw)


def tools(out):
    p = out / 'probe'
    p.mkdir(exist_ok=True)
    # Cross the C++ ABI between a native caller and an LTO archive member.
    (p/'api.h').write_text('#include <array>\nstruct Pair { unsigned long a,b; };\nPair value(const std::array<unsigned long,4>&);\n')
    (p/'value.cpp').write_text('#include "api.h"\nPair value(const std::array<unsigned long,4>& a) { Pair p{}; for(auto x:a){p.a+=x;p.b^=x;}return p;}\n')
    (p/'main.cpp').write_text('#include "api.h"\nextern "C" void _start(){auto p=value({1,2,3,4});register long x0 asm("x0")=(p.a==10 && p.b==4)?0:1;register long x8 asm("x8")=93;asm volatile("svc 0"::"r"(x0),"r"(x8):"memory");__builtin_unreachable();}\n')
    flags = ['-std=gnu++23', '-O2', '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-mno-outline-atomics']
    commands = [[PREFIX+'g++', *flags, '-flto', '-fno-fat-lto-objects', '-c', str(p/'value.cpp'), '-o', str(p/'value.o')],
                [PREFIX+'g++', *flags, '-c', str(p/'main.cpp'), '-o', str(p/'main.o')],
                [PREFIX+'gcc-ar', 'rcsD', str(p/'libprobe.a'), str(p/'value.o')],
                [PREFIX+'g++', *flags, '-flto=2', '-nostdlib', '-static', '-Wl,-e,_start', '-Wl,-Map,'+str(p/'probe.map'), str(p/'main.o'), str(p/'libprobe.a'), '-o', str(p/'probe.elf')],
                ['qemu-aarch64-static', '-cpu', 'max', str(p/'probe.elf')]]
    for i,c in enumerate(commands):
        run(c, p/f'{i}.log')
    (p/'switch-main.cpp').write_text('#include "api.h"\nint main(){auto p=value({1,2,3,4});return p.a==10 && p.b==4 ? 0:1;}\n')
    switch_commands=[
        [PREFIX+'g++',*flags,'-c',str(p/'switch-main.cpp'),'-o',str(p/'switch-main.o')],
        [PREFIX+'g++',*flags,'-flto=2','-specs=/opt/devkitpro/libnx/switch.specs',
         str(p/'switch-main.o'),str(p/'libprobe.a'),'-L/opt/devkitpro/libnx/lib','-lnx',
         '-o',str(p/'switch-probe.elf')]]
    for i,c in enumerate(switch_commands):
        run(c,p/f'switch-{i}.log',env={**os.environ,'DEVKITPRO':'/opt/devkitpro'})
    sections = run([PREFIX+'readelf', '-SW', str(p/'value.o')])
    assert '.gnu.lto_' in sections
    assert '.gnu.lto_' not in run([PREFIX+'readelf', '-SW', str(p/'probe.elf')])
    records = {}
    for n in ['g++', 'gcc-ar', 'gcc-ranlib', 'gcc-nm', 'ld', 'readelf', 'objdump']:
        f=Path(PREFIX+n)
        records[n] = dict(path=str(f), sha256=digest(f), version=run([str(f),'--version']).splitlines()[0])
    compiler = PREFIX+'g++'
    for name in ['lto1', 'lto-wrapper', 'liblto_plugin.so', 'libstdc++.a', 'libgcc.a']:
        option = '-print-prog-name=' if name in ['lto1', 'lto-wrapper'] else '-print-file-name='
        f = Path(run([compiler, option+name]).strip())
        if name == 'liblto_plugin.so' and not f.is_file():
            f = Path(records['lto-wrapper']['path']).with_name(name)
        assert f.is_file(), f
        records[name] = dict(path=str(f), sha256=digest(f))
    for name in ['switch.specs','switch.ld','lib/libnx.a']:
        f=Path('/opt/devkitpro/libnx')/name
        records[name]=dict(path=str(f),sha256=digest(f))
    receipt = dict(control_sha256=CONTROL_HASH, tools=records,
                   format='GCC 15.2 GIMPLE LTO in ELF .gnu.lto_* sections; not LLVM bitcode',
                   compile_add=['-flto', '-fno-fat-lto-objects', '-frandom-seed=<archive-member>'], link_add=['-O2','-flto=2'],
                   archiver='aarch64-none-elf-gcc-ar rcsD; gcc-ranlib -D',
                   linker='Existing aarch64-none-elf-g++ driver with GNU ld 2.45.1 and liblto_plugin.so',
                   unchanged='Compiler, libstdc++, C++ ABI, backend, functional defines and optimization level',
                   native_dependencies=85, lto_translation_units=101,
                   probe='PASS native C++ caller -> slim LTO archive -> plugin -> AArch64 Linux syscall ELF in QEMU',
                   probe_scope='Tools and C++ boundary only; not Horizon, GPU, guest, or NRO validation',
                   switch_link_probe='PASS actual switch.specs, switch.ld and libnx with slim LTO archive; ELF only, not executed',
                   switch_commands=switch_commands,
                   commands=commands)
    write(out/'tools-receipt.json', receipt)
    print('PASS tools receipt', digest(out/'tools-receipt.json'), flush=True)


def plan(out):
    assert digest(CONTROL)==CONTROL_HASH
    native=out/'native';native.mkdir(exist_ok=True)
    run([PREFIX+'ar','x',str(CONTROL)],cwd=native)
    members=run([PREFIX+'ar','t',str(CONTROL)]).splitlines()
    assert len(members)==len(set(members))==186
    entries=[]
    deps={}
    for n in members:
        source_root=next((r for r in ROOTS if (r/n).is_file() and (r/(n+'.json')).is_file() and digest(r/n)==digest(native/n)),None)
        if source_root is None:
            entries.append(dict(member=n, native_sha256=digest(native/n)))
            continue
        command=json.loads((source_root/(n+'.json')).read_text())
        assert command[0]==PREFIX+'g++'
        assert '-O2' in command and not any(x.startswith('-flto') for x in command)
        dep=source_root/(n+'.d')
        assert dep.is_file(),dep
        for s in dep.read_text().replace('\\\n',' ').split()[1:]:
            if s=='\\':continue
            f=Path(s)
            assert f.is_file(),str(f)
            deps[str(f)]=digest(f)
        entries.append(dict(member=n, original_command=command, recipe=str(source_root/(n+'.json')),
                            native_sha256=digest(native/n)))
    assert sum('original_command' in x for x in entries)==101
    write(out/'plan.json',entries)
    write(out/'dependencies.json',deps)
    print('PASS plan: 101 LTO units, 85 unchanged dependencies,',len(deps),'input files',flush=True)


def build(out, jobs):
    receipt=json.loads((out/'tools-receipt.json').read_text())
    assert receipt['control_sha256']==digest(CONTROL)==CONTROL_HASH
    for record in receipt['tools'].values():assert digest(record['path'])==record['sha256']
    deps=json.loads((out/'dependencies.json').read_text())
    def checkdeps():
        for p,h in deps.items():assert digest(p)==h,p
    checkdeps()
    entries=json.loads((out/'plan.json').read_text())
    for d in ['control','lto']:(out/d).mkdir(exist_ok=True)
    def compile_one(e):
        n=e['member']
        if 'original_command' not in e:return
        original=e['original_command']
        results={}
        for mode in ['control','lto']:
            dest=out/mode/n
            c=original.copy()
            c[c.index('-o')+1]=str(dest)
            c[c.index('-MF')+1]=str(dest)+'.d'
            if mode=='lto':c[1:1]=['-flto','-fno-fat-lto-objects','-frandom-seed='+n]
            write(str(dest)+'.json',c)
            if mode!='control' or not dest.is_file() or digest(dest)!=e['native_sha256']:
                run(c,str(dest)+'.log')
            results[mode]=digest(dest)
            if mode=='control':
                assert results[mode]==e['native_sha256'], 'CONTROL MISMATCH '+n
            else:
                assert '.gnu.lto_' in run([PREFIX+'readelf','-SW',str(dest)]),n
        print('PASS '+n,flush=True)
        return dict(member=n,**results)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        results=list(pool.map(compile_one,entries))
    checkdeps()
    lib=out/'libshadps4_videocore_sw2_lto.a'
    assert not lib.exists(), 'Use a new output directory for a clean reproducible build'
    ordered=[str(out/('lto' if 'original_command' in e else 'native')/e['member']) for e in entries]
    run([PREFIX+'gcc-ar','rcsD',str(lib),*ordered])
    run([PREFIX+'gcc-ranlib','-D',str(lib)])
    assert run([PREFIX+'ar','t',str(lib)]).splitlines()==[e['member'] for e in entries]
    def facade(p):
        s=run([PREFIX+'gcc-nm','-g','--defined-only',str(p)])
        return sorted(set(l.split()[-1] for l in s.splitlines() if l.split() and l.split()[-1].startswith('lift_vc_')))
    assert facade(lib)==facade(CONTROL)
    # Re-archive independently: deterministic headers and index, including plugin symbols.
    repeat=out/'repeat.a'
    run([PREFIX+'gcc-ar','rcsD',str(repeat),*ordered]);run([PREFIX+'gcc-ranlib','-D',str(repeat)])
    assert digest(lib)==digest(repeat)
    repeat.unlink()
    write(out/'delivery.json',dict(library=str(lib),sha256=digest(lib),bytes=lib.stat().st_size,
          control_sha256=CONTROL_HASH,control_rebuilt_byte_identical=101,lto_members=101,
          native_dependencies_unchanged=85,objects=[r for r in results if r],facade=facade(lib),
          source_dependencies_sha256=digest(out/'dependencies.json'),tools_receipt_sha256=digest(out/'tools-receipt.json'),
          deterministic_archive=True,physical_validation=False,NRO=False,
          limits=['No Horizon/GPU/guest run; E2 must link and check its final ELF/NRO',
                  '85 third-party dependency objects retain native control code; LTO covers 101 renderer/shader/adapter units']))
    print('PASS library',digest(lib),flush=True)


def platform_native(out):
    """Keep the pre-existing VI_NN macro domain opaque to cross-unit LTO."""
    old=json.loads((out/'delivery.json').read_text())
    write(out/'delivery-lto101-unvalidated.json',old)
    native_unit='src__video_core__renderer_vulkan__vk_platform.cpp.o'
    entries=json.loads((out/'plan.json').read_text())
    lib=out/'libshadps4_videocore_sw2_lto_platform_native.a'
    assert not lib.exists()
    objects=[str(out/('lto' if 'original_command' in e and e['member']!=native_unit else 'native')/e['member']) for e in entries]
    run([PREFIX+'gcc-ar','rcsD',str(lib),*objects]);run([PREFIX+'gcc-ranlib','-D',str(lib)])
    old.update(library=str(lib),sha256=digest(lib),bytes=lib.stat().st_size,lto_members=100,
               additional_native_units=[native_unit],
               native_platform_reason='Original vk_platform.cpp defines VK_USE_PLATFORM_VI_NN privately. Keep exact native control object as an opaque LTO boundary; change no source, macro, ABI or compiler.',
               validation='PENDING whole-archive plugin materialization and functional verification')
    write(out/'delivery.json',old)
    print('Packaged 100 LTO units; original platform native object retained',flush=True)


def verify(out, functional_only=False):
    """Materialize all IR and compare a real video_core routine in AArch64 QEMU."""
    delivery=json.loads((out/'delivery.json').read_text())
    lib=Path(delivery['library'])
    native_units=delivery.get('additional_native_units',[])
    v=out/'verify';v.mkdir(exist_ok=True)
    entries=json.loads((out/'plan.json').read_text())
    for e in entries:
        content=subprocess.check_output([PREFIX+'ar','p',str(lib),e['member']])
        expected=digest(out/'lto'/e['member']) if 'original_command' in e and e['member'] not in native_units else e['native_sha256']
        assert hashlib.sha256(content).hexdigest()==expected,e['member']
    command=[PREFIX+'g++','-O2','-flto=2','-flinker-output=nolto-rel',
             '-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-mno-outline-atomics',
             '-nostdlib','-r','-Werror=odr','-Werror=lto-type-mismatch',
             '-Wl,--whole-archive',str(lib),'-Wl,--no-whole-archive',
             '-o',str(v/'materialized.o')]
    if not functional_only:
        write(v/'materialize-command.json',command)
        run(command,v/'materialize.log')
        assert '.gnu.lto_' not in run([PREFIX+'readelf','-SW',str(v/'materialized.o')])
    # The caller, Linux syscall harness, and memory primitives are fixtures;
    # Regs::SetDefaults itself comes directly from each Switch archive object.
    source=Path(__file__).with_name('regs_probe.cpp')
    entry=next(e for e in entries if e['member']=='src__video_core__amdgpu__regs.cpp.o')
    c=entry['original_command'].copy()
    c[c.index('-c')+1]=str(source)
    c[c.index('-o')+1]=str(v/'probe.o')
    c[c.index('-MF')+1]=str(v/'probe.d')
    c.extend(['-fno-builtin','-fno-tree-loop-distribute-patterns'])
    write(v/'probe-command.json',c);run(c,v/'probe-build.log')
    outputs=[]
    for mode in ['control','lto']:
        elf=v/(mode+'.elf')
        c=[PREFIX+'g++','-O2','-flto=2','-mcpu=cortex-a78c+crypto',
           '-mtp=soft','-fPIE','-mno-outline-atomics','-nostdlib','-static',
           '-Wl,-e,_start','-Wl,--gc-sections',str(v/'probe.o'),
           str(out/mode/entry['member']),'-o',str(elf)]
        write(v/(mode+'-link.json'),c);run(c,v/(mode+'-link.log'))
        output=subprocess.check_output(['qemu-aarch64-static','-cpu','max',str(elf)])
        assert len(output)==0xd000*4
        (v/(mode+'.bin')).write_bytes(output);outputs.append(output)
    assert outputs[0]==outputs[1]
    # Recompile representative IR in a different output directory, rather than
    # merely putting the same object bytes into a second deterministic archive.
    repro=v/'reproduce';repro.mkdir(exist_ok=True)
    samples=['src__common__spin_lock.cpp.o',entry['member'],
             'src__shader_recompiler__frontend__translate__scalar_alu.cpp.o']
    for name in samples:
        c=json.loads((out/'lto'/(name+'.json')).read_text())
        c[c.index('-o')+1]=str(repro/name)
        c[c.index('-MF')+1]=str(repro/(name+'.d'))
        run(c,repro/(name+'.log'))
        assert digest(repro/name)==digest(out/'lto'/name),name
    import struct
    words=struct.unpack('<53248I',outputs[0])
    for offset,value in {0:0,0xa080:0,0xa081:0x80000000,0xa083:0xdeadbeef,
                         0xa00d:0x40004000,0xa204:0x90000,0xa2fa:0x3f800000,
                         0xa317:0x10,0xcfff:0}.items():
        assert words[offset]==value,(offset,words[offset],value)
    result=dict(materialize_all_lto_units=('NOT VALIDATED: previous GCC ICE, see verify/materialize.log' if functional_only else 'PASS: GCC plugin emits native AArch64 for every LTO unit'),
                odr_and_lto_type_mismatch=('No ODR diagnostic in platform-native attempt; compiler aborted before completing verification' if functional_only else 'PASS with warnings treated as errors'),
                regs_defaults='PASS: 53,248 words identical, known defaults checked, overwrite/reset checked by fixture',
                regs_sha256=hashlib.sha256(outputs[0]).hexdigest(),
                recompiled_byte_identical=samples,
                scope='Real Switch Regs::SetDefaults control/candidate; caller/syscalls/memory primitives are QEMU fixtures. No GPU/Horizon/guest coverage.')
    write(out/'verification.json',result)
    print('PASS register-default comparison and reproducibility samples; full-link status in verification.json',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=['tools','plan','build','platform-native','verify','verify-functional'])
    ap.add_argument('output',type=Path)
    ap.add_argument('--jobs',type=int,default=2)
    a=ap.parse_args();o=a.output.resolve();o.mkdir(parents=True,exist_ok=True)
    {'tools':lambda:tools(o),'plan':lambda:plan(o),'build':lambda:build(o,a.jobs),
     'platform-native':lambda:platform_native(o),'verify':lambda:verify(o),
     'verify-functional':lambda:verify(o,True)}[a.stage]()
