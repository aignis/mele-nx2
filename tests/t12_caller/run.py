#!/usr/bin/env python3
"""One hypothesis: missing guest-to-arena conversion in RefreshImage's dirty hash."""
import argparse,hashlib,io,json,os,resource,shutil,subprocess,sys,tarfile
from pathlib import Path
sys.dont_write_bytecode=True
r=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(r/'scripts'))
from t8_gc_g4_overlay import _unwrap
from t12_caller_checkpoint_overlay import apply
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,required=True)
p.add_argument('--switch-results',type=Path,help='Exact 10b library results.json for full caller/callee devkit compilation')
p.add_argument('--nine',type=Path,default=Path('/home/icasula/e1-b5-finalclose-build-20261124'))
p.add_argument('--ten',type=Path,default=Path('/home/icasula/e2-integration-09-b5-2c0-oom/out/t7/overlay'))
a=p.parse_args();o=a.output.resolve();o.mkdir(parents=True,exist_ok=True)
commands=[]
def run(cmd,**kw): commands.append(cmd); return subprocess.run(cmd,check=True,**kw)
def method(text,signature):
    start=text.index(signature); brace=text.index('{',start);depth=1;end=brace+1
    while depth:
        if text[end]=='{':depth+=1
        elif text[end]=='}':depth-=1
        end+=1
    return text[start:end]
def active(path):
    s=path.read_text()
    # The 09 generator used #ifdef; shared unwrapper accepts #if prefixes.
    if s.startswith('#ifdef __SWITCH__'):s=s.replace('#ifdef __SWITCH__','#if defined(__SWITCH__)',1)
    return _unwrap(s)[2]
sources={}
for label,base in [('09',a.nine),('10b',a.ten)]:
    for name in ['vk_rasterizer','vk_shader_hle']:
        path=base/f'src/video_core/renderer_vulkan/{name}.cpp';sources[label+'-'+name]=path
    sources[label+'-texture']=base/'src/video_core/texture_cache/texture_cache.cpp'
# Reproduce the committed 09 generator and verify the accepted snapshot sources.
provenance=o/'source09';provenance.mkdir(exist_ok=True)
archive_command=['git','-C',str(r),'archive','5a78fcad','scripts','renderer','runtime'];commands.append(archive_command)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(archive_command))) as archive:
    archive.extractall(provenance,filter='data')
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','T8_OVERLAY_ROOT':str(provenance/'generated'),'T8_DRAIN_OVERLAY_INPUT':str(provenance/'scripts/t8_drain_overlay.py'),'T8_DRAIN_LIBRARY':str(Path.home()/'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a')}
with (o/'09-generation.log').open('w') as log:
    run([sys.executable,'-B',str(provenance/'scripts/t8_prepare_overlay.py')],env=env,stdout=log,stderr=subprocess.STDOUT)
for key in ('09-vk_rasterizer','09-vk_shader_hle','09-texture'):
    assert sources[key].read_bytes()==(provenance/'generated'/sources[key].relative_to(a.nine)).read_bytes(),key
# The ordinary caller and HLE selection are identical, except 10's prepare guard.
direct={v:method(active(sources[v+'-vk_rasterizer']),'void Rasterizer::DispatchDirect()') for v in ('09','10b')}
assert direct['09']==direct['10b'].replace('    ScopedPrepareGuard prepare_guard;\n','')
assert active(sources['09-vk_shader_hle'])==active(sources['10b-vk_shader_hle'])
if a.switch_results:
    receipts=json.loads(a.switch_results.read_text())
    for key in ('10b-vk_rasterizer','10b-vk_shader_hle','10b-texture'):
        row=next(x for x in receipts if x['source']==str(sources[key]))
        receipt=json.loads(Path(row['receipt']).read_text())
        assert hashlib.sha256(sources[key].read_bytes()).hexdigest()==receipt['source_sha256'],key
baseline={str(p.relative_to(a.ten)):hashlib.sha256(p.read_bytes()).hexdigest() for p in a.ten.rglob('*') if p.is_file() and p.suffix in ('.h','.cpp','.inc','.hpp')}
overlay=o/'overlay';shutil.copytree(a.ten,overlay,dirs_exist_ok=True)
cache=(overlay/'cache-identity.json').read_bytes();apply(r,overlay)
assert (overlay/'cache-identity.json').read_bytes()==cache
updated={str(p.relative_to(overlay)):hashlib.sha256(p.read_bytes()).hexdigest() for p in overlay.rglob('*') if p.is_file() and p.suffix in ('.h','.cpp','.inc','.hpp')}
delta=sorted(k for k in baseline.keys()|updated.keys() if baseline.get(k)!=updated.get(k))
assert delta==['include/t12_caller_checkpoint.h','src/video_core/renderer_vulkan/vk_pipeline_cache.cpp','src/video_core/renderer_vulkan/vk_rasterizer.cpp'],delta
(o/'overlay-delta.json').write_text(json.dumps(dict(changed=delta,cache_identity_unchanged=True),indent=2)+'\n')
caller=method(active(overlay/'src/video_core/renderer_vulkan/vk_rasterizer.cpp'),'void Rasterizer::DispatchDirect()')
# Full actual caller, with only its class qualifier adapted for the small fixture.
prefix={}
for v in ('09','10b'):
    full=method(active(sources[v+'-texture']),'void TextureCache::RefreshImage(Image& image)')
    prefix[v]=full[:full.index('    const u32 num_layers')]+ '    tail = true;\n}'
old='const auto addr = T8::GuestCast<u8*>(image.info.guest_address);'
new='const auto addr = std::bit_cast<u8*>(image.info.guest_address);'
assert prefix['09'].count(old)==1 and prefix['10b'].count(new)==1
assert prefix['09']==prefix['10b'].replace(new,old)
prefix['10b-one-line-control']=prefix['10b'].replace(new,old)
source=r/'runtime/switch/source'
run(['aarch64-linux-gnu-gcc','-std=gnu11','-O2','-c',str(source/'lift_session.c'),'-o',str(o/'session.o')])
xxhash=Path.home()/'e3-t5-f952-20261123/upstream/externals/xxhash'
(o/'notify.cpp').write_text('#include "t12_caller_checkpoint.h"\nextern "C" void fixture_notify_return() {T12Caller::NotifyReturn();}\n')
results=[]
for label,body in prefix.items():
    fixture=(r/'tests/t12_caller/fixture.cpp').read_text().replace('// REFRESH_PREFIX',body).replace('// DISPATCH_DIRECT',caller)
    path=o/(label+'.cpp');path.write_text(fixture)
    exe=o/label
    run(['clang++-19','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-fuse-ld=bfd','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-std=c++17','-O2','-Wall','-Wextra','-Werror','-I'+str(source),'-I'+str(overlay/'include'),'-I'+str(xxhash),str(path),str(o/'notify.cpp'),str(o/'session.o'),'-o',str(exe)])
    for mode in ('bind','hle'):
        case=o/(label+'-'+mode);case.mkdir(exist_ok=True)
        for f in ('fatal.log','session.partial'):(case/f).unlink(missing_ok=True)
        cmd=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(exe),mode];commands.append(cmd)
        with (case/'qemu.log').open('w') as log:
            q=subprocess.run(cmd,cwd=case,stdout=log,stderr=subprocess.STDOUT,timeout=5,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
        expected=-11 if label=='10b' and mode=='bind' else 0
        assert q.returncode==expected,(label,mode,q.returncode,(case/'qemu.log').read_text())
        text=(case/'fatal.log').read_text();lines=[x for x in text.splitlines() if x.startswith('T12_CALLER ')]
        phases=[x.split('phase=')[1].split()[0] for x in lines]
        want=['caller_return','hle_return'] if mode=='hle' else ['caller_return','hle_return','bind_enter']+([] if expected else ['bind_return'])
        assert phases==want,(label,mode,text)
        assert all('build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002' in x for x in lines)
        results.append(dict(version=label,mode=mode,returncode=q.returncode,phases=phases,status='PASS'))
        print('PASS',label,mode,'rc='+str(q.returncode),','.join(phases),flush=True)
(o/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
(o/'results.json').write_text(json.dumps(dict(status='PASS',hypothesis='RefreshImage MaybeCpuDirty hash dereferences a guest offset as a host pointer in 10b',scope='Actual generated DispatchDirect and RefreshImage prefix, real XXH3 and lift_session, AArch64 QEMU; Vulkan/descriptor lookup/GuestCast use explicit seams, no recorded console image state reproduced',sources={k:dict(path=str(v),sha256=hashlib.sha256(v.read_bytes()).hexdigest()) for k,v in sources.items()},cases=results),indent=2)+'\n')
print('PASS: 09 succeeds, 10b SIGSEGV, one-line conversion restores success; caller probe separates HLE short-circuit')

if a.switch_results:
    rows=json.loads(a.switch_results.read_text());verified=[]
    for name in ('vk_pipeline_cache.cpp','vk_rasterizer.cpp'):
        row=next(x for x in rows if x['source'].endswith('/'+name))
        old=str(a.ten);oldroot=old.split('/out/')[0]
        cmd=[x.replace(old,str(overlay)).replace(oldroot,str(r)) for x in row['command']]
        obj=o/(name+'.o');cmd[cmd.index('-o')+1]=str(obj)
        with (o/(name+'.build.log')).open('w') as log:run(cmd,stdout=log,stderr=subprocess.STDOUT)
        asm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(obj)],text=True)
        for bad in ('tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag'):assert bad not in asm.lower(),(name,bad)
        nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(obj)],text=True)
        assert 'T12Caller::pending' in nm
        (o/(name+'.nm')).write_text(nm)
        verified.append(dict(source=name,status='PASS',sha256=hashlib.sha256(obj.read_bytes()).hexdigest()))
        print('PASS devkitA64 full TU + ISA + shared inline handoff',name,flush=True)
    (o/'switch-results.json').write_text(json.dumps(verified,indent=2)+'\n')
    (o/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
