"""Convert exact native GPU target bytes to PNG and compare all RGB pixels with T5."""
from pathlib import Path
from PIL import Image,ImageChops
import hashlib,json
project=Path(__file__).resolve().parents[2];out=project.parent/'e3-t8b-native-20261123';meta=json.loads((out/'run3/target.json').read_text());raw=(out/'run3/target.rgba').read_bytes();fmt=meta['format'];assert fmt in [37,43,44,50],fmt
image=Image.frombytes('RGBA',(meta['width'],meta['height']),raw,'raw','BGRA' if fmt in [44,50] else 'RGBA').convert('RGB');png=out/'flip_2268_native_backend.png';image.save(png)
reference=project.parent/'e3-t5-target1-20261123/flip_2268_target_56420000_run16.png';baseline=Image.open(reference).convert('RGB');assert image.size==baseline.size;diff=ImageChops.difference(image,baseline)
result=dict(png=str(png),png_sha256=hashlib.sha256(png.read_bytes()).hexdigest(),reference=str(reference),reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),width=image.width,height=image.height,nonblack_pixels=sum(v!=(0,0,0) for v in image.getdata()),rgb_differing_pixels=sum(a!=b for a,b in zip(image.getdata(),baseline.getdata())),rgb_max_channel_delta=max(v[1] for v in diff.getextrema()),rgb_difference_bbox=diff.getbbox(),raw_vk_format=fmt,normalization='none; only format-correct raw channel decode; RGB comparison ignores alpha',paths='GPU target before swapchain blit vs T5 Presenter GameOnly screenshot')
# T5 PrepareFrame chooses a view format from VideoOut, not image.info.pixel_format.
# Save this second diagnostic separately: it does NOT repair the actual blit path.
videoout=json.loads((out/'manifest.json').read_text())['presentation']['pixel_format']
assert videoout in [0x80000000,0x80002200]
vo=Image.frombytes('RGBA',image.size,raw,'raw','BGRA' if videoout==0x80000000 else 'RGBA').convert('RGB')
vo_path=out/'flip_2268_native_videoout.png';vo.save(vo_path);vdiff=ImageChops.difference(vo,baseline)
result['videoout_diagnostic']=dict(png=str(vo_path),png_sha256=hashlib.sha256(vo_path.read_bytes()).hexdigest(),pixel_format=videoout,view_vk_format=50 if videoout==0x80000000 else 43,rgb_differing_pixels=sum(a!=b for a,b in zip(vo.getdata(),baseline.getdata())),rgb_max_channel_delta=max(v[1] for v in vdiff.getextrema()),rgb_difference_bbox=vdiff.getbbox(),meaning='T5 VideoOut view interpretation of SAME raw target bytes; actual native blit still uses storage format')
(out/'comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
