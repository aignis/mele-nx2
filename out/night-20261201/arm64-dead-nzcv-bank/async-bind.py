from pathlib import Path
import subprocess,json,hashlib,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/arm64-dead-nzcv-bank';E=O/'async-evidence';I=O.parent/'I02-quota-native'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=json.loads((I/'frozen-inputs.json').read_text());v=json.loads((I/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path'];assert sha(elf)==v['artifacts']['elf_final']['sha256']
# All non-corpus project objects + effective profiler archive, verified by manifest.
rows=[];symbols=[]
for x in frozen[466:532]+[x for x in frozen if 'libguest_profiler' in x['path']]:
 assert sha(x['path'])==x['sha256'];p=subprocess.check_output(['llvm-nm-19','-a',x['path']]).decode();(E/(Path(x['path']).name+'.nm')).write_text(p)
 hits=[l for l in p.splitlines() if re.search(r'exception|signal|sigaction|ThreadContext|SuspendThread|ResumeThread|profil|ctx_switch|abort|setjmp|longjmp',l,re.I)]
 rows.append(dict(input=x,symbol_hits=hits));symbols+=hits
(E/'runtime-input-symbols.json').write_text(json.dumps(rows,indent=2))
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);b,secs,sy,ph=ns['read'](elf)
targets=['__libnx_exception_handler','ctx_switch','lift_quota_tick','pf_block','pf_event','pf_init','pf_shutdown','lift_crash_report_abort','__libnx_exception_entry','__libnx_exception_return','__nx_exception_handler','svcGetThreadContext3','svcSetThreadContext3','svcSetThreadActivity','signal','sigaction']
found={}
for name in targets:
 if name not in sy:continue
 addr,size=sy[name][3:5];size=size or 256
 text=subprocess.check_output(['llvm-objdump-19','-d','--start-address='+str(addr),'--stop-address='+str(addr+size),str(elf)]).decode();(E/(name+'.dis')).write_text(text);found[name]=dict(address=hex(addr),bytes=size)
(E/'final-observers.json').write_text(json.dumps(dict(elf_sha256=sha(elf),symbols=found),indent=2))
print('Bound',len(rows),'runtime/profiler inputs; final observers:',found)
print('Async APIs in runtime objects:',[x for x in symbols if re.search(r'sigaction|ThreadContext|SuspendThread|ResumeThread|SetThreadActivity|signal$',x,re.I)])
print('Profiler symbols:',[x for x in symbols if re.search(r'pf_(block|event|init|shutdown)',x)])
