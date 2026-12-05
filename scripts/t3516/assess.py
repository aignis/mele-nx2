"""Read-only assessment of the #5219 ImageInfo construction fragment; no build."""
from pathlib import Path
import subprocess, hashlib, json, datetime
R=Path('V:/masseffect/me1-sw2'); O=R/'out/t3516'; O.mkdir(exist_ok=True)
base='1322890a6d28708e1c55879b2825b3227c39711c'
G=['git','--git-dir='+str(R/'.git')]
sha=lambda b:hashlib.sha256(b).hexdigest()
files={}
checks={
'renderer/base133/base/video_core/texture_cache/image_info.cpp':['ImageInfo::ImageInfo(const AmdGpu::Image& image','props.is_volume =','bank_swizzle = image.GetBankSwizzle();','UpdateSize();'],
'renderer/base133/base/video_core/texture_cache/image_info.h':['u32 is_volume : 1;','ImageProperties props{};','Extent3D size{1, 1, 1};'],
'renderer/base133/base/video_core/texture_cache/texture_cache.h':[': info{image, desc}, view_info{image, desc},'],
'renderer/base133/layers/01/vk_rasterizer.cpp':['BindTextures(*stage, binding);','std::tuple{tsharp, image_desc}','image_id = texture_cache.FindImage(desc);'],
'renderer/base133/base/video_core/amdgpu/pixel_format.h':['u32 NumBitsPerBlock(DataFormat format);'],
'renderer/base133/base/video_core/renderer_vulkan/liverpool_to_vk.h':['vk::Format SurfaceFormat(']}
for p, needles in checks.items():
 b=subprocess.check_output(G+['show',base+':'+p]); s=b.decode(); hits={n:[i+1 for i,l in enumerate(s.splitlines()) if n in l] for n in needles}; assert all(hits.values()),(p,hits)
 files[p]={'sha256':sha(b),'anchors':hits}
p=R/'out/t2531/upstream.patch'; b=p.read_bytes(); s=b.decode(); assert s.startswith('From 8e23388af83fe31ec6372a29e3940e2b459dfc6d ')
assert 'Construction dropped by 0.5% cpu time' in s
assert '+    const auto image = sharp;' in s
upstream_files=[l.split(' b/',1)[1] for l in s.splitlines() if l.startswith('diff --git ')]
assert not any('test' in p.lower() for p in upstream_files)
sel=R/'out/t3264/link-selection.json'; d=json.loads(sel.read_text()); archive=d['archive']; assert archive['archive'].endswith('/t3216/libvideocore-t3216.a')
mp=R/'out/t3264/switch.map'; member='src__video_core__texture_cache__image_info.cpp.o'; lines=[]
with mp.open(errors='replace') as f:
 for i,l in enumerate(f,1):
  if member in l:
   lines.append({'line':i,'text':l.strip()})
   if len(lines)==2: break
assert lines
r=dict(task='T3516',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base=base,files=files,
 upstream={'commit':'8e23388af83fe31ec6372a29e3940e2b459dfc6d','pr':5219,'patch':str(p),'sha256':sha(b),'claim':'Construction dropped by 0.5% cpu time','interpretation':'Upstream author statement; workload, denominator, compiler, variance and isolated contribution not supplied. Not a measured relative constructor speedup or Switch result.'},
 selection={'path':str(sel),'sha256':sha(sel.read_bytes()),'archive':archive['archive'],'declared_archive_sha256':archive['archive_sha256'],'map':str(mp),'map_member_anchors':lines,'limit':'Selection plus map proves linked member. Immutable F4 source checks prove source delta absent; inherited member source-to-object provenance not re-accredited here.'},
 status='APPLICABLE_MISSING_IN_F4_NO_COMPILE',
 active_route='Rasterizer stage -> BindTextures valid non-null descriptor -> ImageDesc(tsharp,image_desc) -> ImageInfo(image,desc) -> FindImage. Construction precedes cache lookup and occurs even on cache hits; physical call count unknown.',
 candidate='One isolated ImageInfo construction optimization: descriptor local copy, cached format/depth, aggregate property initialization, remove only demonstrably redundant constructor initialization and enable SurfaceFormat/NumBitsPerBlock inlining. Exclude intrusive LRU, bindings, bucket/locking and constexpr BCn/UpdateSize algorithm changes.',
 reuse={'implementation':'Retained upstream patch provides actual constructor and inline-helper implementation; adapt to older F4, do not cherry-pick whole #5219. F4 lacks micro_tiled_mips/tile.h/MAX_MIPS changes shown in the same patch.', 'test':'No tests included in retained upstream patch. T2842/T2531 tests cover binding storage, not ImageInfo construction; cannot claim reusable ImageInfo PASS.', 'required_directed_test':'Differential old/new actual ImageInfo fields, active mip layouts and guest size for VideoOut/color/depth/texture; linear, micro/macro tiled, BCn, 3D, arrays, depth promotion, pow2, samples, mip counts and alt_tile/bank swizzle. Default/null ImageInfo users must retain defined semantics. No test built in this assessment.'},
 estimate={'expected_switch_ms_per_publication':None,'conditional_formula':'Savings = N constructions/publication * avoided ns/construction / 1e6 * critical-path exposed fraction (0..1). All three factors currently unmeasured.', 'upstream_scale_scenario':'Only if upstream 0.5% denotes 0.005 of relevant CPU/publication and the same share transfers, savings = 0.005*C ms. For hypothetical C=20/50/100 ms, 0.10/0.25/0.50 ms CPU; publication benefit 0..that value depending overlap. These are arithmetic scenarios, not measurements or expected F4 gain.', 'decision':'Reasonable small exploratory candidate, no guaranteed positive gain; local compiler may already remove redundant loads/stores. Do not assign 0.5% to total frame or apply it to historical unattributed CP duration.'},
 risks=['Property width/single-byte-store claim must be checked in AArch64 assembly; F4 uses u32 bitfields. Do not silently change ABI/layout.', 'Removing header defaults affects default ImageInfo/ImageDesc paths, not just texture constructor; audit before adapting.', 'Upstream conditional bank_swizzle and alt_tile differs from F4 unconditional GetBankSwizzle; preserve/test semantics rather than assume equivalence.', 'Inline helper relocation must remove out-of-line definitions coherently and rebuild affected consumers. Existing binding objects are not replacement objects.'], compiled=False,production_modified=False)
(O/'assessment.json').write_text(json.dumps(r,indent=2)); print(r['status']); print('F4 anchors:',len(files),'selection/map: PASS; upstream tests: absent')
