from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
root=Path(__file__).resolve().parents[2]
subprocess.run(['python3',root/'tests/t1132/test.py'],check=True)
with TemporaryDirectory() as tmp:
    def run(*cmd):
        subprocess.run(cmd,cwd=tmp,check=True)
    run('cc','-std=gnu11','-ffunction-sections','-fdata-sections','-c',root/'tests/t1132/writer.c',
        '-I'+str(root/'runtime/switch/source'),'-o','writer.o')
    run('g++','-std=c++17','-O1','-fsanitize=address,undefined',root/'tests/t1141/wait.cpp',
        '-I'+str(root/'renderer/switch_videocore/diagnostics'),'writer.o','-Wl,--gc-sections','-o','wait')
    phases=['previous','preparation','dispatch']
    for stop,mode in [(0,'success')]+[(s,m) for s in range(1,4) for m in
            ('submit_hang','wait_hang','before_sync','sink_failure','lost','after_sync')]:
        path=Path(tmp)/f'{stop}-{mode}.log'
        ret=subprocess.run(['./wait',path,str(stop),mode],cwd=tmp)
        assert ret.returncode == (19 if stop else 0)
        expected=[]
        for i,p in enumerate(phases,1):
            for e in ['submit_enter','wait_enter','returned']:
                tick=0 if e=='submit_enter' else i+100
                result=-4 if (i,e,mode)==(stop,'returned','lost') else 0
                expected.append(f'T1141_CPU ordinal=1 phase={p} event={e} tick={tick} result_available={int(e=="returned")} result={result}')
                if i==stop and (e=='submit_enter' and mode=='submit_hang' or
                                e=='wait_enter' and mode in ('wait_hang','before_sync','sink_failure')):
                    break
            if i==stop: break
        assert path.read_text().splitlines()==expected,(stop,mode)
print('PASS 19 durable CPU journal cases')
