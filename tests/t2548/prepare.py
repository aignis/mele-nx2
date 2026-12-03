"""Windows entrypoint. Exact Git bytes, isolated output, no corpus writes."""
from pathlib import Path
import subprocess,argparse,hashlib,json,shutil,re,sys
D=Path(__file__).resolve().parent;W=D.parents[1];R=Path('V:/masseffect/me1-sw2')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert min(shutil.disk_usage(x).free for x in ['C:/','V:/'])>40*1024**3
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W).decode().strip()
tracked=subprocess.check_output(['git','ls-files','tests/t2548'],cwd=W).decode().splitlines();sources=[]
for name in tracked:
 path=W/name;blob=subprocess.check_output(['git','show',commit+':'+name],cwd=W);h=hashlib.sha256(blob).hexdigest();assert h==sha(path),name;sources.append(dict(path=name,sha256=h))
commands=[]
def run(cmd,cwd=None):
 commands.append(list(map(str,cmd)))
 with (O/'prepare.log').open('a')as f:subprocess.run(list(map(str,cmd)),check=True,cwd=cwd,stdout=f,stderr=subprocess.STDOUT)
run(['C:/Program Files/Go/bin/go.exe','build','-mod=vendor','-trimpath','-o',O/'selected.exe','./cmd/selected'],D/'historical')
run(['C:/Program Files/Go/bin/go.exe','vet','-mod=vendor','./cmd/selected','./pkg/emitter','./pkg/lifter'],D/'historical')
sys.path.insert(0,str(D));from generate import generate,adapt
source=R/'out/t2354-f41/sources/code_451.s';before=sha(source);body,_=generate(O,source)
actual=R/'out/t2390-ring-objects/code_451/final.s';text=actual.read_text();start=text.index('_fn_0x1c49380:');end=text.find('\n.globl ',start);assert body==text[start:end]
actual_receipt=json.loads((actual.parent/'compile.json').read_text());assert sha(actual)==actual_receipt['sources'][0]['sha256_after'];assert sha(actual.parent/'code_451.o')==actual_receipt['object']['sha256']
assert sha(R/'out/t2438-f4-thor/thor.elf')=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
run([O/'selected.exe',R/'out/wt-yield/out/lift/guest_image.bin',O/'pcs.json',O])
adapt(O)
linux=lambda p:'/mnt/'+str(p)[0].lower()+str(p)[2:].replace('\\','/')
run(['wsl','-d','Ubuntu','--','python3',linux(D/'build.py'),'--out',linux(O)])
assert sha(source)==before
for row in sources:assert sha(W/row['path'])==row['sha256']
result=json.loads((O/'result.json').read_text());result['actual_F4']=dict(source=str(actual),source_sha256=sha(actual),object_sha256=sha(actual.parent/'code_451.o'),function_body_identical=True);result.update(task='T2548',source_commit=commit,sources=sources,prepare_commands=commands,source=dict(path=str(source),sha256=before,unchanged=True),profile=dict(path='metadata/tasks/T2544/top50.csv',symbol='_fn_0x1c49380',rank=43,samples=42,denominator=9290),historical_revision='dc9f7a45c74a40331421a60b1e148781f67cef32',t1190_revision='68e615f4c6a3d89b4970aadab331051963708d69')
result['artifacts']['prepare.log']=sha(O/'prepare.log')
(O/'receipt.json').write_text(json.dumps(result,indent=2));print('T2548 PASS',O)
