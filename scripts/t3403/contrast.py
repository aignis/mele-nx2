"""Compare available F4 archive receipts to actual selected native inputs."""
from pathlib import Path
import json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3403';F=R/'out/t2181-f2'
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=json.loads((O/'source-options.json').read_text());comparisons=[];options=[]
for row in rows:
 name=row['name'];member='backend.cpp.o'if name=='aux/backend'else 'src__video_core__amdgpu__liverpool.cpp.o'if name=='aux/liverpool'else 'src__'+name.replace('/','__')+'.o';p=F/(member+'.receipt.json')
 if not p.exists():continue
 q=json.loads(p.read_text());sources=q.get('sources',[]);switch_flags=[x for x in q['command']if x.startswith('-D')];options.append(dict(name=name,switch_defines=switch_flags,native_defines=row['defines'],switch_only=sorted(set(switch_flags)-set(row['defines'])),native_only=sorted(set(row['defines'])-set(switch_flags))))
 comparisons.append(dict(name=name,f4_member=member,f4_receipt=str(p),f4_receipt_sha256=h(p),f4_sources=sources,native_source_sha256=row['source_sha256'],same_source=any(x.get('sha256_before')==row['source_sha256']for x in sources)))
# Preserve diffs of project code only. No binary or captured game memory is embedded.
for row in rows:
 if row['name'] not in ['aux/backend','aux/liverpool']:continue
 basepath='renderer/base133/layers/01/backend.cpp'if row['name']=='aux/backend'else 'renderer/base133/layers/09/liverpool.cpp';base=subprocess.check_output(['git','-C',str(R),'show','50623881:'+basepath],text=True);native=subprocess.check_output(['git','-C',str(R),'show','cf5520db:scripts/t3396/fixtures/'+('backend.cpp'if row['name']=='aux/backend'else 'liverpool.cpp')],text=True);import difflib
 (O/(row['name'].split('/')[1]+'-vs-f4.diff')).write_text(''.join(difflib.unified_diff(base.splitlines(True),native.splitlines(True),fromfile='50623881:'+basepath,tofile=row['name'])))
result=dict(task='T3403',comparisons=comparisons,options=options,conclusions=['__SWITCH__ is absent on native, so code branches and memory model differ even when full source bytes match','T8B_NATIVE_DIAGNOSTICS adds image readback and scheduler.Finish; not F4 OFF scheduling','ME1_PC_PIPELINE_CACHE_OVERLAY/T8_DIRTY_SCANNER_TEST/T8_CACHE_HORIZON_TEST select bank behavior','Debug Vulkan ABI correction retains assertions; production F4 uses NDEBUG','Native backend is byte-identical to the available F4 backend receipt; Liverpool differs only in the two diagnostic mapping predicates, using native MemoryManager::IsMappedRange instead of T8::mapped. The Destination boolean is ignored and the EOP packet handler remains unchanged','Native resources are snapshot V1, not resource versions or reads/writes recorded per consumption','EOP diagnostic ignores Destination boolean; original SignalFence/TryWriteBacking/memcpy remains active','Replay success does not prove validity of EOP stores or completeness of all reads'])
(O/'f4-contrast.json').write_text(json.dumps(result,indent=2));print('F4 receipt comparisons',len(comparisons),'same sources',sum(x['same_source']for x in comparisons),'different',[x['name']for x in comparisons if not x['same_source']])
