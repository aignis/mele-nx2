from pathlib import Path
import sys,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2309-f3';B=Path('/tmp/me1-build/t2309-dispatch');B.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
src=R/'out/t2273-jump-metadata/dispatch/dispatch_gen.c';header=O/'source/runtime/bare/guest_context_abi.h';obj=B/'dispatch_gen.o';rec=O/'dispatch_gen.compile.json';commit=json.loads((O/'recipe.json').read_text())['source_commit']
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-O2','-fPIE','-mtp=soft','-mcpu=cortex-a78c+crypto','-include',str(header),'-c',str(src),'-o',str(obj)]
r,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(rec),command=cmd,generated_sources=[str(src)],source_repo=str(R),source_commit=commit,headers=[('runtime/bare/guest_context_abi.h',str(header))]);assert rc==0,err
shutil.copy2(obj,O/'dispatch_gen.o');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
(O/'dispatch.json').write_text(json.dumps(dict(member='dispatch_gen.o',path=str(O/'dispatch_gen.o'),sha256=sha(O/'dispatch_gen.o'),receipt=str(rec),receipt_sha256=sha(rec),generated_source_sha256=sha(src),reason='Switch TLS soft; original received dispatch omitted -mtp=soft'),indent=2)+'\n')
