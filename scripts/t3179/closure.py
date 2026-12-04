from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3179/closure');O.mkdir(exist_ok=True);S=W/'runtime/switch/source';g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
def function(text,name):
 a=text.index('void '+name+'(');b=text.index('{',a);depth=1;i=b+1
 while depth:depth+=(text[i]=='{')-(text[i]=='}');i+=1
 return text[a:i]
(O/'shutdown.inc').write_text('\n'.join(function((S/file).read_text(),name) for file,name in [('lift_session.c','lift_session_detach_log'),('lift_session.c','lift_session_close_files'),('lift_overlay.c','lift_overlay_shutdown'),('lift_nro_io.c','lift_log_close')]))
(O/'finalize.inc').write_text(function((S/'runtime_lift.c').read_text(),'lift_capture_exit_finalize'))
subprocess.run(['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(S),'-c',str(S/'lift_capture_exit.c'),'-o',str(O/'exit.o')],check=True)
results=[]
for fixture in ['late_sync','pre_exit']:
 src=subprocess.check_output(g+['show','ab1b2dbb:scripts/t3178/'+fixture+'.c'],text=True).replace('static FILE *g_overlay_log;','static FILE *g_overlay_log; static unsigned g_overlay_closed;')
 (O/(fixture+'.c')).write_text(src);cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(S),'-I'+str(O),str(O/(fixture+'.c')),str(O/'exit.o'),'-Wl,--wrap=fsync','-o',str(O/fixture)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 for earlier in ['0','1']:
  p=subprocess.run([str(O/fixture),earlier],capture_output=True,text=True);(O/(fixture+'-'+earlier+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;results.append(dict(case=fixture,earlier_ENOSPC=earlier=='1',stdout=p.stdout))
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',cases=results,scope='Actual extracted finalizer and six descriptor closers; reused ab1b2dbb fixtures; sampler/profile/session_end side effects stubbed'),indent=2));print('PASS preserved finalizer, six fds, late EIO and first cause')
