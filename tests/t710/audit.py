#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=r/'out/t710'
base='2ff8019f80e5929bc4b3827667c31192bc5e0cf5'
def old(f):return subprocess.check_output(['git','-C',str(r),'show',base+':runtime/switch/source/'+f],text=True)
def strip_include(text):return text.replace('#include "lift_audio_timing.h"'+chr(10),'')
def remove_lines(text,lines):
 for line in lines:text=text.replace(line+chr(10),'')
 return text
v=remove_lines(strip_include((s/'lift_audio_sw2.c').read_text()),['            int timing_full=0;','                timing_full=1;'])
start=v.index('            if (active()) {'+chr(10)+'                uint64_t timing_wait=')
end=v.index(chr(10)+'            }',start)+len(chr(10)+'            }')
v=v[:start]+'            if (active()) pause_producer();'+v[end:]
assert v==old('lift_audio_sw2.c'),'Native policy changed'
v=remove_lines(strip_include((s/'lift_audio_cadence.inc').read_text()),[
 'static uint64_t at_generation[4];',' ADD(&at_generation[p],1);',
 ' lift_audio_timing_native(slot(p),begin,end);',' lift_audio_timing_empty(index,ns);'])
assert v==old('lift_audio_cadence.inc'),'T684 semantics changed'
v=strip_include((s/'lift_audio3d.cpp').read_text())
start=v.index('struct AudioTimingScope {');end=v.index(chr(10)+'};',start)+4;v=v[:start]+v[end:]
v=remove_lines(v,[' AudioTimingScope timing(name,(unsigned)a[5]);',' lift_audio_timing_locked(timing.timing);'])
assert v==old('lift_audio3d.cpp'),'Audio3d behavior changed'
v=remove_lines(strip_include((s/'lift_dispatch.c').read_text()),[
 '    static _Thread_local unsigned char nc_audio_timing[4096];',
 '        nc_audio_timing[h] = (unsigned char)lift_audio_timing_op(name);',
 '    if(audio_timing_op)lift_audio_timing_dispatch_end(&audio_timing);',
 '    const unsigned audio_timing_op = nc_audio_timing[h];'])
start=v.index('#ifdef ME1_AUDIO'+chr(10)+'    LiftAudioTiming audio_timing;')
end=v.index('#endif'+chr(10),start)+len('#endif'+chr(10));v=v[:start]+v[end:]
assert v==old('lift_dispatch.c'),'Dispatch behavior changed'
for f in ('lift_hle_io.c','lift_audio_core.c','lift_audio_core.h','lift_audio3d_upstream.inc','lift_audio_session.c','lift_threads.c','lift_sync.c'):
 assert (s/f).read_text()==old(f),f
v=(s/'lift_audio_diag.h').read_text().replace(' + 38u)',' )').replace('34u )','34u)')
v=v.replace(' uint64_t timing_ms; unsigned timing_started;','')
assert v==old('lift_audio_diag.h'),'Unexpected ABI changes'
v=remove_lines((s/'lift_audio_diag.c').read_text(),[
 '#include "lift_audio_timing.inc"','        emit_audio_timing(reader,now_ms,reader->batch,sink,context);'])
assert v==old('lift_audio_diag.c')
producer=(s/'lift_audio_timing.inc').read_text().split('static void emit_audio_timing(')[0]
assert not any(x in producer for x in ('printf','sink(', 'malloc(', 'fopen(', 'write(', 'sleep(', 'mutexLock('))
assert '#define AT_EVENT_CAP 8u' in producer
allowed={'lift_audio_timing.h','lift_audio_timing.inc','lift_audio_cadence.inc','lift_audio3d.cpp','lift_audio_sw2.c','lift_audio_diag.c','lift_audio_diag.h','lift_dispatch.c'}
changed=subprocess.check_output(['git','-C',str(r),'diff','--name-only',base,'--','runtime'],text=True).splitlines()
assert all(Path(f).name in allowed for f in changed)
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';b=out/'switch/build-runtime-lift-gfx'
objects=['lift_audio3d.o','lift_audio_sw2.o','lift_audio_diag.o','lift_audio_session.o','lift_dispatch.o','lift_hle_io.o']
consumers=subprocess.check_output(['git','-C',str(r),'grep','-l','-F','lift_audio_diag.h','--','runtime'],text=True).splitlines()
assert {Path(f).stem+'.o' for f in consumers}.issubset(set(objects))
for obj in objects:
 deps=(b/obj).with_suffix('.d').read_text()
 assert str(r/'runtime/switch/source') in deps
symbols=subprocess.check_output([nm,'--defined-only',str(b/'lift_audio_diag.o')],text=True)
for fn in ('dispatch_begin','dispatch_end','hle_begin','locked','hle_end','native','wait','empty'):
 assert ' lift_audio_timing_'+fn in symbols,fn
sources={}
for obj in objects:
 dep=(b/obj).with_suffix('.d').read_text().replace(chr(92)+chr(10),' ')
 for word in dep.split():
  p=Path(word)
  if p.is_file() and str(p).startswith(str(r)+'/runtime/'):
   sources[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
tests=json.loads((out/'results.json').read_text())
assert all(x['modes']==9 for x in tests)
for arch in ('host','aarch64'):
 for mode in range(9):
  assert 'T710_REAL_PATH_PHASE_SEPARATION_PASS' in (out/arch/(str(mode)+'.log')).read_text()
 for mode in range(5):
  assert 'T684_REAL_AUDIO3D_VIRTUAL_CADENCE_PASS' in (r/'out/t684'/arch/(str(mode)+'.log')).read_text()
report=dict(base=base,tests=tests,session=json.loads((r/'out/t684/session-instrumented/results.json').read_text()),
 generated_input=json.loads((out/'switch/generated-input.json').read_text()),
 objects={n:dict(path=str(b/n),sha256=hashlib.sha256((b/n).read_bytes()).hexdigest()) for n in objects},
 source_hashes=sources,commands=json.loads((out/'switch/switch-command.json').read_text()),
 integration='Replace all six runtime objects together; AudioDiagReader expanded, AudioDiagSnapshot unchanged. No video_core .a/header changes. Compile from this tree only.',
 scope='Observation only: PCM mixing, queue sizes, cadence, native wait behavior, upstream Audio3d and runtime scheduling match base66.',
 units='CLOCK_MONOTONIC wall ns; cumulative counters/lifetime maxima. Difference complete matching 5s batches. tag=native TLS identity, guest=runtime slot; op1=bed,2=advance,3=push.',
 limitations=['outside includes other guest/HLE/dispatch-tail work and descheduling, not guest CPU time.',
 'dispatch starts at resolved audio dispatch, not trampoline/name resolution.',
 'body includes native_ns; full_ns/mutex_ns are subsets of native_ns.',
 'History cap8, max8 accepted per monotonic 5s bucket; deduplicate seq; dropped/contention expose loss.',
 'Summaries approximate across writers; completed calls may straddle snapshots.',
 'Physical cause pending; no NRO or FTP.'],
 nro_generated=False,ftp_performed=False)
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
branch=subprocess.check_output(['git','-C',str(r),'branch','--show-current'],text=True).strip()
remote=subprocess.check_output(['git','-C',str(r),'ls-remote','origin','refs/heads/'+branch],text=True).split()
report.update(commit=head,branch=branch,remote_verified=bool(remote and remote[0]==head),
 tree_clean=not subprocess.check_output(['git','-C',str(r),'status','--porcelain'],text=True))
(out/'delivery.json').write_text(json.dumps(report,indent=2)+chr(10))
print('T710_BASE66_POLICY_SCOPE_NO_IO_DEPFILES_AND_SYMBOLS_PASS')
