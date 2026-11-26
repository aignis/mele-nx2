from pathlib import Path
import subprocess,tempfile,json,re
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence';S=R/'runtime/switch/source'
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1500:]
for name in ['lift_session','lift_memory_file']:
 run(['gcc','-O2','-D__SWITCH__','-I'+str(T/'fake'),'-c',S/(name+'.c'),'-o',O/(name+'-mock.o')],name+'-mock')
run(['gcc','-O2','-I'+str(S),'-I'+str(T/'fake'),T/'cpu_calls.c',T/'fake_fs.c',O/'cpu-wrap.o',O/'lift_session-mock.o',O/'lift_memory_file-mock.o','-o',O/'platform-calls'],'platform-link')
rows=[]
for mode in ['success','oom','abort']:
 d=Path(tempfile.mkdtemp(prefix='platform-'+mode+'-',dir=O));p=subprocess.run([str(O/'platform-calls'),str(d),mode],cwd=d,capture_output=True,text=True,timeout=10)
 text=next(d.rglob('t276-memory.log')).read_text();before=[l for l in text.splitlines() if l.startswith('MEM ') and 'phase=before' in l];after=[l for l in text.splitlines() if l.startswith('MEM ') and 'phase=after' in l];assert len(before)==1
 if mode=='abort':assert p.returncode!=0 and not after
 else:assert p.returncode==0 and len(after)==1
 (E/('platform-'+mode+'.log')).write_text(text);rows.append(dict(mode=mode,returncode=p.returncode))
(E/'platform-results.json').write_text(json.dumps(dict(status='PASS',scope='production Switch FsFile backend with host mock FS service honoring flushed writes and offsets; not real Horizon service',cases=rows),indent=2))
print('PASS FsFile backend success/OOM/abort')
