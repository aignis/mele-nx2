from pathlib import Path
import subprocess,sys,json,shutil,hashlib,datetime
O=Path(__file__).resolve().parent;R=O.parents[2];W=Path('/tmp/me1-build/t1783');W.mkdir(exist_ok=True,parents=True)
for disk in ['/mnt/c','/mnt/v']:assert shutil.disk_usage(disk).free>=40_000_000_000
commit=json.loads((O/'publication.json').read_text())['commit'];source=O/'code_008.s';obj=W/'code_008.o';tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';wrapper=O.parent/'renderer-lab/compile_with_receipt.py'
cmd=[tool,'-c','-mcpu=cortex-a78c+crypto',str(source),'-o',str(obj)]
args=['python3',str(wrapper),'--object',str(obj),'--object-name','code_008.o','--output-receipt',str(O/'code_008.o.receipt.json'),'--source-repo','/home/icasula/e1-spin-fastpath/src','--source-commit',commit,'--source',str(source.relative_to(R))+'='+str(source),'--']+cmd
r=subprocess.run(args,capture_output=True,text=True);(O/'compile.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stdout+r.stderr
shutil.copy2(obj,O/'code_008.o');print('incremental object',obj.stat().st_size,hashlib.sha256(obj.read_bytes()).hexdigest())
