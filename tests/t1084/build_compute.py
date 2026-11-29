"""Build destination89 compute writer/reader with isolated host session identity."""
from pathlib import Path
import argparse,hashlib,json,subprocess
p=Path(__file__).resolve().parents[2];r=Path('/home/icasula/e2-t1062-nro89/out/t1059/tree')
a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);o=a.parse_args().out;o.mkdir(parents=True,exist_ok=False)
s=(r/'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();start=s.index('void RegisterPipelineData(const ComputePipelineKey&');end=s.index('\nvoid RegisterPipelineData(const GraphicsPipelineKey&',start);writer=s[start:end]
source=p/'tests/t1084/compute_variant.cpp';assert writer.replace('Storage::DataBase','CaptureDB').replace('Storage::BlobType::PipelineKey','0') in source.read_text()
base=json.loads((p/'out/t1078/decoder-final/build.json').read_text());cmd=base['compile'];cmd[1:1]=['-I'+str(r)];cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(o/'tool.o');cmd[cmd.index('-MF')+1]=str(o/'tool.d')
original=p/'out/t73/pc-current/session.o';subprocess.run(['objcopy','--redefine-sym','lift_session_build=t1084_unused_session_build',str(original),str(o/'session-host.o')],check=True)
link=[x for x in base['link'] if not x.endswith('/out/t1078/decoder-final/decode.o') and x!=str(original)];link[1:1]=[str(o/'tool.o'),str(o/'session-host.o')];link[link.index('-o')+1]=str(o/'tool')
cwd=next(j[2] for j in json.loads((p/'out/t73/pc-current/commands.json').read_text()) if j[0]=='shader_recompiler/recompiler.cpp')
for name,argv in [('compile',cmd),('link',link)]:
 with (o/(name+'.log')).open('w') as log:
  result=subprocess.run(argv,cwd=cwd,stdout=log,stderr=log)
  if result.returncode:raise RuntimeError(name+' failed; see '+str(o/(name+'.log')))
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(o/'build.json').write_text(json.dumps(dict(compile=cmd,link=link,cwd=cwd,writer_original=writer,IO_only_replacements=['Storage::DataBase -> CaptureDB','Storage::BlobType::PipelineKey -> 0'],tool_sha256=sha(o/'tool'),source_sha256=sha(source),original_host_session_sha256=sha(original),isolated_host_session_sha256=sha(o/'session-host.o')),indent=2)+'\n')
print(o/'tool')
