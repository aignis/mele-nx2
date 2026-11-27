"""ME1 dump-only importer. Sealed T587 engine remains unchanged."""
import argparse
import __future__
import dataclasses
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import tkinter as tk
from tkinter import ttk, filedialog
import prepare_engine_host as advanced

HOME = Path(sys.executable).resolve().parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parent.parent
PAYLOAD = HOME / "resources"
ENGINE = PAYLOAD / "engine"

def output_path(dump):
    for i in range(10000):
        target = Path(dump) / ("switch" if i == 0 else "switch-"+str(i+1))
        if not target.exists(): return target
    raise ValueError("Demasiadas salidas existentes")

def publish_sd(source, dump):
    for attempt in range(10000):
        target=output_path(dump)
        try:
            Path(source).rename(target)
            return target
        except FileExistsError:
            continue
    raise ValueError("No se pudo reservar una salida nueva")

def detect(job):
    go = shutil.which("go")
    if not go:
        go = next((str(p) for p in [Path(os.environ.get("ProgramFiles","C:/Program Files"))/"Go/bin/go.exe",Path.home()/"go/bin/go.exe"] if p.is_file()),None)
    if not go: raise ValueError("Falta Go Windows. Instálalo antes de continuar; no se instalará automáticamente.")
    subprocess.run([go,"version"],check=True,capture_output=True)
    if not shutil.which("wsl"): raise ValueError("Falta WSL con Ubuntu. No se instalará automáticamente.")
    profile=json.loads((PAYLOAD/"backend.json").read_text(encoding="utf-8"))
    # Resolve an installed backend at the sealed revision, independent of Windows exports.
    code="""import json,subprocess;from pathlib import Path
p=json.loads(Path(__import__('sys').argv[1]).read_text());home=Path.home()
candidates=[Path(p['backend']).parents[1],*home.glob('*prepare*')]
for root in candidates:
 try:
  rev=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True).strip()
  if rev=='46d1fcaa1bde5d9cdfa7d3a20b67b9793fe6a6d5':
   p['backend']=str(root/'tools/prepare_sd.py');print(json.dumps(p));break
 except Exception: pass
else:raise SystemExit('Falta backend WSL sellado 46d1fcaa y recursos B1/SDK. No se instalarán automáticamente.')
"""
    profile_win=job.stage/"profile.json";profile_win.write_text(json.dumps(profile),encoding="utf-8")
    linux=subprocess.check_output(["wsl","-d","Ubuntu","--","wslpath","-a",profile_win.as_posix()],text=True).strip()
    result=subprocess.run(["wsl","-d","Ubuntu","--","python3","-c",code,linux],capture_output=True,encoding="utf-8")
    if result.returncode: raise ValueError(result.stderr.strip() or "Ubuntu/backend no disponible")
    profile=json.loads(result.stdout);profile_win.write_text(json.dumps(profile),encoding="utf-8")
    job.profile=profile;job.backend=profile['backend']
    job.say("Comprobando recursos B1 y herramientas WSL…")
    # Check the actual link tools before touching dump contents.
    check="from pathlib import Path;import shutil;assert all(Path(x).is_file() for x in ['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','/opt/devkitpro/tools/bin/elf2nro']), 'Faltan SDK/toolchains WSL';assert shutil.which('make'), 'Falta make'"
    job.run(["wsl","-d","Ubuntu","--","python3","-c",check],ENGINE)
    job.run(["wsl","-d","Ubuntu","--","python3",job.backend,"--cli","--check-resources","--config",linux],ENGINE)
    job.say("Requisitos comprobados; shaders se compilarán en consola")
    return go

def prepare(dump, cancel, emit, current):
    dump=Path(dump).resolve()
    if not (dump/"ME1/LTCG-BioGame.elf").is_file(): raise ValueError("Selecciona el dump CUSA19500 A0100 que contiene ME1/LTCG-BioGame.elf")
    module=advanced.engine(ENGINE)
    # Stage alongside the dump, on the same filesystem for atomic publication.
    work=Path(tempfile.mkdtemp(prefix=".me1-import-",dir=dump.parent))
    job=module.Job(emit);job.cancel=cancel;job.stage=work;current[0]=job
    emit("Staging conservado en caso de cancelación: "+str(work))
    go=detect(job);job.check()
    result=job.prepare(dump,work/"package",job.profile['resources'],go,job.profile['receipt'])
    job.check()
    report=json.loads((result/"provenance.json").read_text(encoding="utf-8"))
    report['importer']={'publication':'atomic rename of SD directory','shaders_offline':False}
    (result/"sd/import-provenance.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    # Windows rename fails when a target appeared concurrently; never replace it.
    target=publish_sd(result/"sd",dump)
    emit("Listo: "+str(target));return target

def gui(test=None):
    win=tk.Tk();win.title("Mass Effect 1 · Preparar para Switch");win.geometry("860x630");win.minsize(720,520)
    style=ttk.Style(win);style.theme_use("clam")
    style.configure("TFrame",background="#f3f5f8");style.configure("TLabel",background="#f3f5f8",foreground="#202b40",font=("Segoe UI",11));style.configure("Title.TLabel",font=("Segoe UI",24,"bold"));style.configure("TButton",padding=9)
    outer=ttk.Frame(win,padding=26);outer.pack(fill="both",expand=True)
    ttk.Label(outer,text="Mass Effect 1",style="Title.TLabel").pack(anchor="w")
    ttk.Label(outer,text="Prepara tus archivos para Switch",font=("Segoe UI",14)).pack(anchor="w",pady=(0,18))
    ttk.Label(outer,text="Edición soportada: CUSA19500 A0100 · incluye ME1/LTCG-BioGame.elf",wraplength=790).pack(anchor="w")
    row=ttk.Frame(outer);row.pack(fill="x",pady=15);dump=tk.StringVar()
    entry=ttk.Entry(row,textvariable=dump);entry.pack(side="left",fill="x",expand=True)
    def browse():
        path=filedialog.askdirectory(title="Seleccionar dump del juego")
        if path:dump.set(path)
    choose=ttk.Button(row,text="Seleccionar juego…",command=browse);choose.pack(side="right",padx=(10,0))
    ttk.Label(outer,text="Salida: carpeta switch dentro del dump. Si existe, se crea switch-2, switch-3…\nTus archivos originales se conservan.",wraplength=790).pack(anchor="w")
    ttk.Label(outer,text="Shaders: compilación en consola; precarga offline pendiente.",wraplength=790).pack(anchor="w",pady=(8,14))
    status=tk.StringVar(value="Selecciona tu dump para comenzar")
    ttk.Label(outer,textvariable=status,wraplength=790).pack(anchor="w")
    bar=ttk.Progressbar(outer,maximum=6);bar.pack(fill="x",pady=10)
    actions=ttk.Frame(outer);actions.pack(fill="x")
    log=tk.Text(outer,height=12,bg="#172033",fg="#e4eaf5",font=("Consolas",10),wrap="word",state="disabled");log.pack(fill="both",expand=True,pady=(14,0))
    events=queue.Queue();cancel=threading.Event();current=[None];thread=[None];result=[None]
    def worker(value):
        try:result[0]=prepare(value,cancel,events.put,current)
        except Exception as exc:events.put("Cancelado: "+str(exc) if cancel.is_set() else "No se pudo preparar: "+str(exc))
        finally:events.put(None)
    def start():
        if thread[0] and thread[0].is_alive():return
        cancel.clear();result[0]=None;status.set("Comprobando requisitos…")
        choose.configure(state="disabled");entry.configure(state="disabled");button.configure(state="disabled")
        thread[0]=threading.Thread(target=worker,args=(dump.get(),),daemon=True);thread[0].start()
    button=ttk.Button(actions,text="Preparar para Switch",command=start);button.pack(side="left")
    def stop():cancel.set();status.set("Cancelando; esperando parada del proceso…")
    cancel_button=ttk.Button(actions,text="Cancelar",command=stop);cancel_button.pack(side="right")
    def open_output():
        target=result[0] or (Path(dump.get())/"switch")
        if target.is_dir():os.startfile(target)
    ttk.Button(actions,text="Abrir salida",command=open_output).pack(side="left",padx=10)
    def poll():
        while not events.empty():
            event=events.get()
            if event is None:
                choose.configure(state="normal");entry.configure(state="normal");button.configure(state="normal")
            else:
                status.set(event);m=re.match(r"([1-6])/6",event)
                if m:bar['value']=int(m[1])
                log.configure(state="normal");log.insert("end",event+"\n");log.see("end");log.configure(state="disabled")
        win.after(100,poll)
    def close():
        if thread[0] and thread[0].is_alive():stop()
        else:win.destroy()
    win.protocol("WM_DELETE_WINDOW",close);poll()
    if test:
        spec=json.loads(Path(test).read_text(encoding="utf-8"));dump.set(spec['dump'])
        tracked=[];original=subprocess.Popen
        def observe(*a,**kw):
            child=original(*a,**kw);tracked.append(child);return child
        subprocess.Popen=observe;began=time.monotonic();stopped=[None];target=[None]
        def drive():
            live=[p for p in tracked if p.poll() is None and isinstance(p.args,(list,tuple)) and len(p.args)>1 and p.args[1]=='run']
            if stopped[0] is None and (live or (thread[0] and not thread[0].is_alive()) or time.monotonic()-began>180):
                target[0]=live[0] if live else None;stopped[0]=time.monotonic();cancel_button.invoke()
            if stopped[0] is not None and not thread[0].is_alive():
                job=current[0];staging=str(job.stage) if job else None
                report={'gui_driven':True,'target_pid':target[0].pid if target[0] else None,'target_rc':target[0].poll() if target[0] else None,'cancel_seconds':time.monotonic()-stopped[0],'staging':staging,'staging_exists':bool(staging and Path(staging).exists()),'final_exists':(Path(spec['dump'])/'switch').exists(),'children':[{'pid':p.pid,'rc':p.poll(),'args':list(map(str,p.args))} for p in tracked],'log':log.get('1.0','end')}
                Path(spec['result']).write_text(json.dumps(report,indent=2),encoding='utf-8');subprocess.Popen=original;win.destroy();return
            win.after(50,drive)
        win.after(100,button.invoke);win.after(150,drive)
    win.mainloop();return 0

def main():
    try:
        if len(sys.argv)>1 and sys.argv[1].endswith('.py'):
            script=Path(sys.argv[1]).resolve()
            if script.parent != (ENGINE/'tools').resolve():raise ValueError('Script no perteneciente al motor incluido')
            sys.path.insert(0,str(script.parent));sys.argv=sys.argv[1:];runpy.run_path(str(script),run_name='__main__');return 0
        ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--gui-test',help=argparse.SUPPRESS);a=ap.parse_args()
        return gui(a.gui_test)
    except Exception as exc:print('ERROR: '+str(exc),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
