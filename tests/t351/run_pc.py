import argparse,os,subprocess,json,hashlib,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--baseline',type=Path,default=Path('/home/icasula/e1-t338-bank/run-8ed619d9a631/on-alias'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False);(a.output/'userdata').mkdir()
e=dict(os.environ,ME1_T8_CACHE_DIR=str(a.output/'cache'),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(a.output/'userdata'))
with (a.output/'run.log').open('w') as f:result=subprocess.run(['xvfb-run','-a',str(a.binary),'/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json','0x56420000'],cwd=a.output,env=e,stdout=f,stderr=f,timeout=240)
log=(a.output/'run.log').read_text();assert result.returncode==0,(result.returncode,log[-2000:]);assert 'T351_HOST_IMPORT' in log,'host import not active';assert 'T292_BANK_PASS' in log
images=sorted(a.output.glob('present-*.png'));assert images
for x in images:assert x.read_bytes()==(a.baseline/x.name).read_bytes(),x
base_log=(a.baseline/'run.log').read_text()
def vma(t):
 m=re.search(r'T292_BANK_PASS .*blocks_before=(\d+)',t);assert m;return int(m.group(1))
before,after=vma(base_log),vma(log);assert before-after>=256*1024*1024,(before,after)
evidence={'png':[{'name':x.name,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in images], 'vma_block_bytes_before':before,'vma_block_bytes_after':after,'delta_bytes':after-before,'pc_import_bytes':2143289344,'pc_scope':'2 GiB allocation limit; synthetic partial arena, remaining guest addresses use VMA','reference':str(a.baseline)}
(a.output/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n');print('T351_PC_PASS',evidence)
