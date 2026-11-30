from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];O=R/'out/t1268';O.mkdir(parents=True,exist_ok=True)
S=R/'runtime/switch/source/lift_overlay.c'
assert 'if(sub)lift_overlay_cpu_metrics_line(rows[11],128,lift_registered_cpu_enabled());' in S.read_text()
subprocess.run(['gcc','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',str(R/'tests/t1268/visible.c'),str(S),'-o',str(O/'visible')],check=True)
out=subprocess.check_output([str(O/'visible')],text=True);assert '< OFF >' in out and '< ON >' in out;(O/'visible.log').write_text(out);print(out)
x=json.loads(Path('/home/icasula/e1-t1256-cpu-metrics/out/t1256/commands.json').read_text())['candidate/lift_overlay']['command'];i=x.index('-c');x[i+1]=str(S);x[x.index('-o')+1]=str(O/'lift_overlay.o')
with (O/'compile.log').open('w') as log:subprocess.run(x,check=True,stdout=log,stderr=log)
(O/'command.json').write_text(json.dumps(x,indent=2))
