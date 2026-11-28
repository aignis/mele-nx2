"""Run actual Tk controls on Windows; controlled subprocess first, optional real Vulkan runner."""
import argparse,importlib.util,json,subprocess,sys,time,tkinter as tk
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--repo',default='/home/icasula/e2-t747-gui-stop');p.add_argument('--resources',type=Path);p.add_argument('--game',type=Path);a=p.parse_args()
rootdir=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('launcher',rootdir/'tests/t285_phase1/launcher.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
root=tk.Tk();app=m.App(root);controlled=a.resources is None
a.output.mkdir(parents=True,exist_ok=False)
if controlled:
    receipt=a.output/'controlled.json';receipt.write_text('{}');game=a.output
    m.command=lambda repo,resources,game,output,*args:[sys.executable,str(Path(__file__).with_name('controlled.py')),str(output)]
else:receipt=a.resources;game=a.game
for key,value in dict(repo=a.repo,resources=str(receipt),game=str(game),output=str(a.output)).items():app.values[key].set(value)
app.timeout.set(180);app.start_button.invoke();proc=app.proc;assert proc is not None
started=time.monotonic();stopped=None;image_before=None;deadline=started+210
# An unrelated owned process must survive the stop operation.
sentinel=subprocess.Popen([sys.executable,'-c','import time;time.sleep(240)'])
try:
    while time.monotonic()<deadline:
        root.update();time.sleep(.03)
        if stopped is None and (controlled or app.last_image is not None):
            image_before=app.last_image;app.stop_button.invoke();stopped=time.monotonic()
        if app.proc is None:break
    assert app.proc is None,'GUI still running'
    assert proc.poll() is not None,'launcher child still alive'
    assert stopped is not None,'runner exited before stop: '+app.logs.get('1.0','end')
    assert time.monotonic()-stopped<25,'stop exceeded bound'
    assert app.result and app.result['reason']=='STOP_REQUESTED'
    assert sentinel.poll() is None,'unrelated process was killed'
    assert app.stop_pending is False
    assert json.dumps(app.result) in app.logs.get('1.0','end').replace('\n','') or 'STOP_REQUESTED' in app.logs.get('1.0','end')
    if controlled:assert app.result['child_reaped'] and app.last_image is None
    else:assert app.image is not None and app.last_image is not None and Path(app.last_image[0]).is_file()
    bank_check=None
    if not controlled:
        qpid=json.loads((app.output/'command.json').read_text())['pid']
        code='import json;from pathlib import Path;p='+str(qpid)+';print(json.dumps(dict(child_alive=Path("/proc/"+str(p)).exists(),reservation=json.loads(Path("/home/icasula/qemu-bank.lock").read_text()))))'
        bank_check=json.loads(subprocess.check_output(['wsl.exe','-d','Ubuntu','--','python3','-c',code],text=True))
        assert not bank_check['child_alive'] and bank_check['reservation']['owner'] is None
    report=dict(bank_check=bank_check,pass_=True,controlled=controlled,elapsed=time.monotonic()-started,stop_seconds=time.monotonic()-stopped,output=str(app.output),result=app.result,last_image=app.last_image,unrelated_alive=True,launcher_rc=proc.returncode)
    (a.output/'gui-stop.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
finally:
    (a.output/'gui.log').write_text(app.logs.get('1.0','end'),encoding='utf-8')
    if app.proc is not None:app.stop()
    sentinel.terminate();sentinel.wait(timeout=5)
    root.destroy()
