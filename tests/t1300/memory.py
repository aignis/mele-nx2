from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];o=R/'out/t1300';old=Path('/home/icasula/e1-t1281-transfer/out/t1281/library')
pairs=[('threads',o/'threads-control.o',o/'lift_threads.o'),('dispatch',o/'lift_dispatch-control.o',o/'lift_dispatch.o'),('overlay',o/'lift_overlay-control.o',o/'lift_overlay.o'),('core',o/'control/profiler.c.o',o/'library/profiler.c.o'),('adapter',o/'control/switch_capture.c.o',o/'library/switch_capture.c.o'),('capture',old/'capture.c.o',o/'library/capture.c.o'),('bridge',old/'bridge.S.o',o/'library/bridge.S.o')]
def size(p):
 v=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-size',str(p)],text=True).splitlines()[1].split();return dict(zip(['text','data','bss'],map(int,v[:3])))
rows=[]
for n,a,b in pairs:
 x,y=size(a),size(b);rows.append(dict(name=n,control=x,candidate=y,delta={k:y[k]-x[k] for k in x}))
d=dict(objects=rows,total_delta={k:sum(x['delta'][k] for x in rows) for k in ['text','data','bss']});(o/'memory-by-object.json').write_text(json.dumps(d,indent=2));print(d['total_delta'])
