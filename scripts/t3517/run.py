from pathlib import Path
import subprocess,tarfile,io,json,hashlib,shutil,time,statistics
R=Path('/mnt/v/masseffect/me1-sw2'); O=R/'out/t3517';O.mkdir(exist_ok=True)
B=Path('/tmp/me1-build/t3517'); B.mkdir(parents=True,exist_ok=True)
g=['git','--git-dir='+str(R/'.git')];base='1322890a6d28708e1c55879b2825b3227c39711c'
raw=subprocess.check_output(g+['archive',base,'renderer/base133/base']); (O/'sources.tar').write_bytes(raw)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(B,filter='data')
S=B/'renderer/base133/base'; U=Path('/home/icasula/e3-t5-f952-20261123/upstream');
p=S/'video_core/texture_cache/image_info.cpp'; src=p.read_text(); hdr=p.with_suffix('.h').read_text()
a=src.index('ImageInfo::ImageInfo(const AmdGpu::Image&'); z=src.index('\nbool ImageInfo::IsCompatible',a)
old=src[a:z]; new=old.replace('const AmdGpu::Image& image','const AmdGpu::Image& sharp').replace('    tile_mode =', '    const bool is_depth = desc.is_depth;\n    const auto image = sharp;\n    const auto data_fmt = image.GetDataFmt();\n    tile_mode =',1).replace('if (desc.is_depth)', 'if (is_depth)').replace('        props.is_depth = true;\n','').replace('image.GetDataFmt()', 'data_fmt')
new=new.replace('const auto data_fmt = data_fmt;', 'const auto data_fmt = image.GetDataFmt();')
x=new.index('    props.is_tiled =');y=new.index('    size.width',x)
new=new[:x]+'''    props = ImageProperties{
        .is_volume = type == AmdGpu::ImageType::Color3D,
        .is_tiled = image.IsTiled(),
        .is_pow2 = static_cast<u32>(image.pow2pad),
        .is_block = AmdGpu::IsBlockCoded(data_fmt),
        .is_depth = is_depth,
    };
'''+new[y:]
new=new.replace('    bank_swizzle = image.GetBankSwizzle();\n','').replace('    alt_tile = Libraries::Kernel::sceKernelIsNeoMode() && image.alt_tile_mode;', '''    if (image.alt_tile_mode) {
        bank_swizzle = sharp.GetBankSwizzle();
        alt_tile = Libraries::Kernel::sceKernelIsNeoMode();
    }''')
# Preserve F4 layout and UpdateSize; upstream texture body and redundant-default removal only.
for name,body in [('Old',old),('New',new)]:
 h=hdr
 if name=='New':
  for x,y in [('ImageProperties props{};', 'ImageProperties props;'),('vk::Format pixel_format = vk::Format::eUndefined;', 'vk::Format pixel_format;'),('Extent3D size{1, 1, 1};','Extent3D size;'),('u32 num_bits{};','u32 num_bits;'),('u32 num_samples = 1;','u32 num_samples;'),('u32 pitch{};','u32 pitch;'),('AmdGpu::TileMode tile_mode = AmdGpu::TileMode::DisplayLinearAligned;','AmdGpu::TileMode tile_mode;'),('AmdGpu::ArrayMode array_mode = AmdGpu::ArrayMode::ArrayLinearAligned;', 'AmdGpu::ArrayMode array_mode;'),('VAddr guest_address{};', 'VAddr guest_address;'),('u32 guest_size{};', 'u32 guest_size;')]:h=h.replace(x,y)
 h=h.replace('ImageInfo','ImageInfo'+name).replace('ImageProperties','ImageProperties'+name);(B/('info'+name+'.h')).write_text(h)
 s=src[:a]+body+src[z:];s=s.replace('ImageProperties','ImageProperties'+name).replace('"video_core/texture_cache/image_info.h"','"info'+name+'.h"').replace('ImageInfo','ImageInfo'+name)
 # Drop unrelated constructors and methods so no untested external contracts are stubbed.
 st=s.index('ImageInfo'+name+'::ImageInfo'+name+'(const AmdGpu::Image&'); en=s.index('\nbool ImageInfo'+name+'::IsCompatible',st)
 us=s.index('void ImageInfo'+name+'::UpdateSize()'); ue=s.index('\ns32 ImageInfo'+name+'::MipOf',us)
 prefix=s[:s.index('static vk::Format ConvertPixelFormat')]
 (B/(name+'.cpp')).write_text(prefix+s[st:en]+s[us:ue]+'\n}\n')
(O/'old-constructor.txt').write_text(old);(O/'new-constructor.txt').write_text(new)
# Retain exact UpdateSize for inspection; only class name differs between TUs.
(O/'UpdateSize.txt').write_text(src[src.index('void ImageInfo::UpdateSize()'):src.index('\ns32 ImageInfo::MipOf')])
receipt=json.loads((R/'out/t3396/video_core__texture_cache__image_info.cpp.receipt.json').read_text())
cmd=receipt['command']; flags=[];i=1
while i<len(cmd):
 t=cmd[i]
 if t in ['-c','-o','-MF','-MT','-MQ']:
  i+=2;continue
 if t.endswith('.cpp') or t in ['-MD','-MMD']:i+=1;continue
 if t.startswith('-I/tmp/me1-build/'):i+=1;continue
 flags.append(t);i+=1
flags=['-I'+str(B),'-I'+str(S)]+flags
# Commands and final outcome written even on failure.
(O/'flags.json').write_text(json.dumps(flags,indent=2))
for f in ['Old.cpp','New.cpp']:
 if '--resume' in __import__('sys').argv and f!='New.cpp' and (B/(f+'.o')).exists():continue
 c=['clang++-19',*flags,'-ffunction-sections','-fdata-sections','-c',str(B/f),'-o',str(B/(f+'.o'))]
 p=subprocess.run(c,capture_output=True,text=True);(O/(f+'.log')).write_text(p.stdout+p.stderr)
 print(f,p.returncode,flush=True)
 if p.returncode: print(p.stderr[-4000:]);raise SystemExit(1)
shutil.copyfile(Path(__file__).with_name('bank.cpp'),B/'bank.cpp')
for name,path in [('tiling',S/'video_core/amdgpu/tiling.cpp'),('pixel',S/'video_core/amdgpu/pixel_format.cpp'),('vk',S/'video_core/renderer_vulkan/liverpool_to_vk.cpp'),('bank',B/'bank.cpp')]:
 if name!='bank' and '--resume' in __import__('sys').argv and (B/(name+'.o')).exists():continue
 c=['clang++-19',*flags,'-ffunction-sections','-fdata-sections','-c',str(path),'-o',str(B/(name+'.o'))]
 p=subprocess.run(c,capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr)
 print(name,p.returncode,flush=True)
 if p.returncode:print(p.stderr[-4000:]);raise SystemExit(1)
c=['clang++-19','-stdlib=libc++','-Wl,--gc-sections',*map(str,B.glob('*.o')),str(U.parent/'build/externals/spdlog/libspdlog.a'),str(U.parent/'build/_deps/fmt-build/libfmt.a'),'-pthread','-o',str(B/'bank')]
p=subprocess.run(c,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);print('link',p.returncode,flush=True)
if p.returncode:print(p.stderr[-6000:]);raise SystemExit(1)
p=subprocess.run([str(B/'bank')],capture_output=True,text=True,timeout=120);(O/'result.log').write_text(p.stdout+p.stderr);print(p.stdout);print(p.stderr);assert p.returncode==0
for f in ['bank','Old.cpp','New.cpp','infoOld.h','infoNew.h','bank.cpp']:shutil.copyfile(B/f,O/f)


subprocess.run(['python3',str(Path(__file__).with_name('summarize.py'))],check=True)
