"""Reuse successful real Vulkan objects; bypass A and require its early-free assertion."""
import argparse
import json
import os
from pathlib import Path
import subprocess

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--gpu',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
    rows=json.loads((a.gpu/'commands.json').read_text())
    compile=next(r['command'].copy() for r in rows if '-c' in r['command'] and r['command'][r['command'].index('-c')+1].endswith('ab-direct.cpp'))
    original=Path(compile[compile.index('-c')+1]).read_text()
    assert original.count('Candidate115::Retire(scheduler,[&]{')==1
    src=o/'negative.cpp';src.write_text(original.replace('Candidate115::Retire(scheduler,[&]{','scheduler.DeferOperation([&]{'))
    old_object=compile[compile.index('-o')+1];compile[compile.index('-c')+1]=str(src);compile[compile.index('-o')+1]=str(o/'main.o')
    link=next(r['command'].copy() for r in rows if r['command'][0]=='clang++-19' and '-Wl,--gc-sections,--wrap=write,--wrap=fsync,--wrap=close' in r['command'])
    link[link.index(old_object)]=str(o/'main.o');link[link.index('-o')+1]=str(o/'capture')
    for command in [compile,link]:subprocess.run(command,check=True,capture_output=True)
    run=next(r['command'].copy() for r in rows if len(r['command'])==4 and r['command'][2]=='witness')
    run[0]=str(o/'capture');run[1]=str(o/'witness');Path(run[1]).mkdir()
    env=dict(os.environ,VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json',MESA_SHADER_CACHE_DISABLE='true')
    p=subprocess.run(run,capture_output=True,text=True,env=env)
    (o/'result.log').write_text(p.stdout+p.stderr)
    assert p.returncode!=0 and '!released115' in p.stderr
    (o/'receipt.json').write_text(json.dumps(dict(status='PASS',negative='bypassing A releases real shader source at intermediate Finish; asserted before dispatch',returncode=p.returncode),indent=2)+'\n')
    print('PASS negative real Vulkan: premature source retirement detected')

if __name__=='__main__':main()
