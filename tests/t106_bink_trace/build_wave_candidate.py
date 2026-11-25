from pathlib import Path
import subprocess,json,sys,re
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t62-bank-20261125c');d=json.loads((base/'commands.json').read_text());s=(base/'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text();s,n=re.subn(r'\.needs_lds_barriers = .*?,\n', '.needs_lds_barriers = true,\n',s,flags=re.S);assert n==2,n;(bank/'pipeline_cache.cpp').write_text(s)
cc=next(x['command'].copy() for x in d if '-c' in x.get('command',[]) and x['command'][x['command'].index('-c')+1].endswith('/vk_pipeline_cache.cpp'));cc[cc.index('-c')+1]=str(bank/'pipeline_cache.cpp');cc[cc.index('-o')+1]=str(bank/'pipeline_cache.o')
link=json.loads(Path('/home/icasula/e3-t106-candidate/commands.json').read_text())[-1].copy();link=[str(bank/'pipeline_cache.o') if x==str(base/'native/pipeline_cache.o') else '/home/icasula/e3-bink-diag-20261124/shared_memory_barrier_pass_fix.o' if x.endswith('shared_memory_barrier_pass.cpp.o') else x for x in link];assert '/home/icasula/e3-bink-diag-20261124/shared_memory_barrier_pass_fix.o' in link;link[link.index('-o')+1]=str(bank/'replay')
for label,c in [('compile',cc),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(bank/'commands.json').write_text(json.dumps([cc,link],indent=2))
