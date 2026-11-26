from pathlib import Path
import subprocess,tempfile,json
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence';S=R/'runtime/switch/source';D=R/'renderer/switch_videocore/diagnostics';U=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')
flags=['-std=c++20','-O2','-I'+str(S),'-I'+str(D),'-I'+str(U/'vma/include'),'-I'+str(U/'vulkan-headers/include')]
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1500:]
run(['gcc','-O2','-c',S/'lift_session.c','-o',O/'session.o'],'retry-session')
for mode in ['retry','m2']:
 source=T/('retry_reasons.cpp' if mode=='retry' else 'm2_reasons.cpp');extra=[D/'t196_buffer_diag.cpp'] if mode=='retry' else ['-D__SWITCH__']
 run(['g++',*flags,source,*extra,O/'session.o','-o',O/(mode+'-reasons')],mode+'-reasons-build')
 root=Path(tempfile.mkdtemp(prefix=mode+'-reasons-',dir=O));run([O/(mode+'-reasons'),root],mode+'-reasons-run')
 if mode=='retry':
  text=next(root.rglob('t272-stages.log')).read_text();assert 'reason=not_device_oom' in text and 'memory_id=1' in text
 else:
  text=next(root.rglob('emergency.log')).read_text();assert 'origin=M2.retry.existing_block' in text and 'origin=M2.skip.dedicated' in text
 (E/(mode+'-reasons.log')).write_text(text)
(E/'retry-reasons.json').write_text(json.dumps(dict(status='PASS',M1='host OOM skips retry once, logical memory_id retained',M2='existing-block retry and dedicated skip recorded using Switch branch; allocation calls stubbed'),indent=2))
print('PASS explicit M1 and M2 retry/omission reasons')
