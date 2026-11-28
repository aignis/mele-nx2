from pathlib import Path
import json,subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t721/exact-probe-build';out.mkdir(parents=True,exist_ok=True)
p=Path('/home/icasula/e2-t721-pc-runtime/out/t721');j=next(x for x in json.loads((p/'rebuild-results.json').read_text()) if x['source']==str(p/'backend.cpp'))
src=Path(j['source']).read_text();needle='auto& out=prepare_output(c,image,videoout_format(r.group.attrib.pixel_format),slot);';assert src.count(needle)==1
probe='image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},c.scheduler->CommandBuffer()); native_readback(*c.instance,*c.scheduler,image.GetImage(),image.info.pixel_format,image.info.size.width,image.info.size.height,r.address,image.info.guest_size,"before-copy");'
src=src.replace(needle,probe+needle);(out/'backend.cpp').write_text(src)
cmd=[str(out/'backend.cpp') if x==j['source'] else str(out/'backend.o') if x==j['object'] else str(out/'backend.d') if x==str(Path(j['object']).with_suffix('.d')) else x for x in j['command']];(out/'compile.json').write_text(json.dumps(cmd))
with (out/'compile.log').open('w') as log:c=subprocess.run(cmd,stdout=log,stderr=log)
print('COMPILE',c.returncode,flush=True);assert c.returncode==0
cmd=json.loads((p/'link-command.json').read_text());cmd=[str(out/'backend.o') if x==j['object'] else str(out/'lift-host') if x==str(p/'lift-host') else '-Wl,-Map='+str(out/'lift-host.map') if x.startswith('-Wl,-Map=') else x for x in cmd];(out/'link.json').write_text(json.dumps(cmd))
with (out/'link.log').open('w') as log:c=subprocess.run(cmd,stdout=log,stderr=log)
print('LINK',c.returncode,flush=True);assert c.returncode==0
