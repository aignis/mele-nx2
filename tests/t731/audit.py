#!/usr/bin/env python3
"""Source invariants, exact changed consumers and uniform Switch delivery receipt."""
from pathlib import Path
import subprocess,json,hashlib,re
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=r/'out/t731';base='7851e245'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def old(name):return subprocess.check_output(['git','-C',str(r),'show',base+':runtime/switch/source/'+name],text=True)
# Full behavior-sensitive files remain exact, including mixer, producer, buffers,
# cadence and dispatch (the latter recompiles only for the diagnostic struct ABI).
for name in ['lift_audio3d.cpp','lift_audio3d_upstream.inc','lift_audio_sw2.c','lift_audio_core.c','lift_audio_core.h','lift_audio_cadence.inc','lift_dispatch.c','lift_audio_session.c','lift_sync.h','lift_sync.c']:
 assert (s/name).read_text()==old(name),name
io=(s/'lift_hle_io.c').read_text()
io=io.replace('#include "lift_audio_timing.h"'+chr(10),'').replace('#include "lift_audio_cadence.h"'+chr(10),'')
start=io.index(' uint64_t audio_io_begin=');end=io.index(' copy=audio_ports[slot];lift_mutex_unlock(&io_lock);',start)+len(' copy=audio_ports[slot];lift_mutex_unlock(&io_lock);')
io=io[:start]+' lift_mutex_lock(&io_lock);copy=audio_ports[slot];lift_mutex_unlock(&io_lock);'+io[end:]
assert io==old('lift_hle_io.c')
threads=(s/'lift_threads.c').read_text().replace('#include "lift_audio_timing.h"'+chr(10),'')
a=threads.index('/* T731:');b=threads.index('#endif'+chr(10)+'}',a)+len('#endif'+chr(10)+'}')
provider=threads[a:b];assert 'InfoType_ThreadTickCount' in provider and 'TickCountInfo_Total' in provider
assert 'g_current_idx!=18' in provider and '*generation=g_threads[18].generation' in provider
assert not any(x in provider for x in ['printf','malloc','lift_mutex_lock','svcSleepThread'])
threads=threads[:a]+threads[b:]
threads=chr(10).join(l for l in threads.splitlines() if not any(x in l for x in ['uint64_t audio_wait_start=','if(audio_wait_start)audio_observed_wait_ns+=']))
assert ''.join(threads.split())==''.join(old('lift_threads.c').split()),'Thread behavior changed'
producer=(s/'lift_audio_timing.inc').read_text().split('static void emit_audio_timing(')[0]
assert not any(x in producer for x in ['printf','sink(', 'malloc(', 'fopen(', 'write(', 'sleep(', 'mutexLock('])
assert '#define AT_EVENT_CAP 8u' in producer and '#define AT_OUTSIDE_NS 40000000ull' in producer
assert 'for(unsigned i=0;i<AT_EVENT_CAP;i++)' in (s/'lift_audio_timing.inc').read_text()
results=json.loads((out/'results.json').read_text());real=json.loads((r/'out/t731-real/results.json').read_text())
assert all(x['modes']==13 for x in results) and all(x['modes']==5 for x in real)
assert len(results)==len(real)==2
for arch in ['host','aarch64']:
 l=(r/'out/t731-real'/arch/'11.log').read_text();v=int(re.search(r'T731_IO_OBSERVED mode=11 io_lock_ns=([0-9]+)',l)[1]);assert v>=60000000
 assert 'native_ns=' in l
session=json.loads((out/'session/results.json').read_text());assert len(session)==4
b=out/'switch/build-runtime-lift-gfx'
objects=['lift_audio3d.o','lift_audio_sw2.o','lift_audio_diag.o','lift_audio_session.o','lift_dispatch.o','lift_hle_io.o','lift_threads.o']
consumers=subprocess.check_output(['git','-C',str(r),'grep','-l','-F','lift_audio_timing.h','--','runtime/switch/source'],text=True).splitlines()
# .inc is consumed only by lift_audio_diag.c; public .h isn't a translation unit.
assert {Path(f).stem+'.o' for f in consumers if f.endswith(('.c','.cpp'))}.issubset(set(objects))
sources={};obj={}
for name in objects:
 dep=(b/name).with_suffix('.d');deps=dep.read_text().replace(chr(92)+chr(10),' ').split()
 assert str(s/('lift_audio_diag.h' if name=='lift_audio_session.o' else 'lift_audio_timing.h')) in deps,name
 for d in deps:
  p=Path(d)
  if p.is_file() and p.is_relative_to(r):sources[str(p)]=sha(p)
 obj[name]={'path':str(b/name),'sha256':sha(b/name),'bytes':(b/name).stat().st_size,'depfile':str(dep),'depfile_sha256':sha(dep)}
# Confirm actual object entry points and no incompatible source/header tree.
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
for name,token in [('lift_threads.o','lift_audio_thread_sample'),('lift_audio_diag.o','lift_audio_timing_io_lock')]:
 assert ' T '+token in subprocess.check_output([nm,str(b/name)],text=True)
thread_cmd=json.loads((out/'switch/switch-threads-command.json').read_text())
assert 'T73_SIX_CORE=1' in thread_cmd and 'NORING=1' in thread_cmd
assert 'DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1' in thread_cmd
receipt={'status':'PASS','base':base,'commit':subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip(),'objects':obj,'source_hashes':sources,'tests':results,'real_io_tests':real,'session_tests':session,
 'compile_profiles':'One source/header tree. Six audio consumers retain the exact T710 profile installed in NRO68; new lift_threads observer preserves the NRO66/68 six-core native, NOLOG/FAST_HLE and NORING profile.',
 'measurement':'body contains IO acquisition then native; native includes producer full/mutex waits. CPU and explicit wait samples are separate nested observations; never add wall/native/full/mutex/IO/CPU/wait components.',
 'selection':'At most 8 retained events: 4 latest empty, 2 largest Push bodies, 2 largest other events per class five-second bucket. Normal outside <=40ms does not enter. Events may repeat; deduplicate seq. dropped includes replacements and rejected smaller maxima.',
 'limitations':['CPU sampling supported only for native slot18, paired with thread generation and syscall rc. Other slots show invalid CPU samples. Port and thread generations are distinct.','CPU endpoints are adjacent to wall timestamps, not simultaneous. Aggregate summaries include a last thread_generation and generation_changes; exceptional events carry paired identity.','Explicit wait coverage is native_pause and native semaphore-condition calls only. Their elapsed duration includes rescheduling delay. Other guest mutex/condition/GPU waits remain unclassified; IO lock and native ring waits have separate nested counters.','No physical-clock/performance/audio validation; no NRO/FTP.']}
(out/'delivery.json').write_text(json.dumps(receipt,indent=2)+chr(10))
print('PASS exact mixer/cadence/buffers/scheduling, 36 host/QEMU scenarios, session, seven uniform Switch objects; '+str(out/'delivery.json'))
