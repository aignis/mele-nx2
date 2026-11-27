#!/usr/bin/env python3
"""Windows GUI / CLI ME1 SD preparer, T583/T587.

GUI: scripts/prepare-sd.cmd
CLI: scripts/prepare-sd.cmd --cli --dump V:/path/to/dump --destination V:/new/package
     --go "C:/Program Files/Go/bin/go.exe"
Resources only: --cli --check-resources --config PROFILE.json (no package).
Both CLI modes require --config PROFILE.json; no temporary paths are assumed.
Full Linux preparation is unsupported and rejects before staging.
Dump, destination and Go use Windows paths. Resources, receipt and backend use
Linux paths in Ubuntu. Windows runs extraction/imagepack/verification/filelist;
WSL rebuilds the NRO with that filelist using sealed B1/VideoCore from NRO54.
Only ME1 CUSA19500 A0100 LTCG-BioGame.elf is supported. Other editions block.
Copy only the completed package's sd/ contents to SD. No automatic FTP.
Shaders currently compile on the console; offline loading is pending a separate
runtime capability, and vkpc is never treated as portable.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = None
RECEIPT = None
RECEIPT_SHA = 'b725de8a181bb8dcc71c80806b6608b76783605d2ec4ccb6f44c8a31d7bdfaf3'
SHADERS = 'Shaders: compilación en consola; vkpc depende de dispositivo/driver/build. Sin precarga offline ni copia de caches.'

class Cancelled(Exception): pass
class Blocked(Exception): pass

def require(ok, message):
    if not ok: raise Blocked(message)

def linux_path(value):
    p = Path(value).resolve()
    require(p.is_relative_to('/home/icasula'), 'Ruta requerida bajo /home/icasula: '+str(p))
    return p

class Job:
    def __init__(self, emit=print):
        self.cancel = threading.Event()
        self.emit = emit
        self.log = None
    def check(self):
        if getattr(self,'cancel_file',None) and self.cancel_file.exists(): self.cancel.set()
        if self.cancel.is_set(): raise Cancelled('Cancelado; staging parcial conservado')
    def say(self, text):
        self.emit(text)
        if self.log:
            self.log.write(text+'\n'); self.log.flush()
    def digest(self, path):
        h=hashlib.sha256()
        with Path(path).open('rb') as f:
            while True:
                self.check(); b=f.read(4*1024*1024)
                if not b: break
                h.update(b)
        return h.hexdigest()
    def copy(self, src, dst):
        dst.parent.mkdir(parents=True, exist_ok=True)
        h=hashlib.sha256()
        with src.open('rb') as i, dst.open('xb') as o:
            while True:
                self.check(); b=i.read(4*1024*1024)
                if not b: break
                o.write(b); h.update(b)
        require(self.digest(dst)==h.hexdigest(), 'Hash de copia incorrecto: '+str(dst))
        return h.hexdigest()
    def run(self, argv, cwd):
        self.check(); self.say('Ejecutando '+repr(list(map(str,argv))))
        with (self.stage/'commands.jsonl').open('a',encoding='utf-8') as record:
            record.write(json.dumps({'argv':list(map(str,argv)),'cwd':str(cwd)},ensure_ascii=True)+'\n')
        # File output avoids pipe deadlocks and keeps cancellation responsive.
        with (self.stage/'commands.log').open('ab') as log:
            proc=subprocess.Popen(list(map(str,argv)),cwd=cwd,stdout=log,stderr=subprocess.STDOUT,env=getattr(self,'env',None),**({'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}))
            try:
                while proc.poll() is None:
                    self.check(); time.sleep(.1)
            except BaseException:
                if os.name=='nt' and str(argv[0]).lower()=='wsl':
                    (self.stage/'cancel.request').touch()
                    # Wait for cooperative acknowledgement. A timeout must not
                    # abandon a live Linux process or call os.killpg on Windows.
                    while proc.poll() is None:
                        try:proc.wait(timeout=1)
                        except subprocess.TimeoutExpired:continue
                elif os.name=='nt':
                    subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    proc.wait()
                else:
                    try:os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                    try:proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                raise
        require(proc.returncode==0, 'Etapa fallida; consultar commands.log')
    def validate_resources(self, receipt=RECEIPT):
        require(hasattr(self,'profile'),'Seleccionar configuración JSON validada')
        receipt=linux_path(receipt or self.profile['receipt'])
        require(self.digest(receipt)==RECEIPT_SHA, 'Recibo NRO54 no acreditado')
        seal=json.loads(receipt.read_text())
        require(seal['check_nro']=='PASS' and seal['run_link']=='PASS' and seal['qemu']['status']=='PASS', 'Barreras incompletas')
        for name,expected in seal['evidence_sha256'].items():
            require(self.digest(linux_path(name))==expected, 'Evidencia alterada: '+name)
        require(self.digest(linux_path(seal['path']))==seal['sha256'], 'NRO alterado')
        require(self.digest(linux_path(seal['elf']))==seal['elf_sha256'], 'ELF alterado')
        resource=Path(self.profile['resources'])
        verification=json.loads((resource/'out/t579-qemu/corpus-verification.json').read_text())
        require(len(verification['objects'])==466, 'Corpus no contiene 466 objetos')
        require(resource.resolve()==Path(seal['evidence_directory']).parents[1].resolve(),'Recursos no corresponden al recibo sellado')
        corpus=Path(self.profile['corpus_rsp']).parent/'b1/objects'
        response=Path(self.profile['corpus_rsp']).read_text().splitlines()
        require(len(response)==466 and set(response)=={str(corpus/x['name']) for x in verification['objects']},'Respuesta corpus distinta del B1 verificado')
        for entry in verification['objects']:
            require(self.digest(corpus/entry['name'])==entry['b1_sha256'], 'Corpus B1 alterado: '+entry['name'])
        self.say('PASS recursos sellados NRO54: evidencia, NRO, ELF y 466 objetos B1; sin regenerar corpus')
        return seal

    def prepare(self, dump, destination, resources=RESOURCE, go='go', receipt=RECEIPT):
        self.check()
        if os.name=='nt':
            from prepare_sd_native import prepare_windows
            return prepare_windows(self,dump,destination,resources,go,receipt)
        raise Blocked('Preparación completa en Linux no soportada; use Windows. No se ha creado staging.')
    def finish(self, report):
        (self.stage/'provenance.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        self.log.close(); self.log=None

def load_profile(path):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    for key in ['resources','receipt','backend','corpus_rsp','work_root']:
        value=data.get(key,'')
        require(isinstance(value,str) and value.startswith('/home/icasula/') and not '..' in Path(value).parts,'Ruta Linux inválida: '+key)
    return data

def gui():
    import tkinter as tk
    from tkinter import filedialog,ttk
    win=tk.Tk();win.title('Preparador ME1 SD - T587');win.geometry('900x620')
    events=queue.Queue();job=None;fields={}
    for row,label in enumerate(['Dump','Destino nuevo','Go ejecutable','Perfil JSON']):
        var=tk.StringVar(value=(shutil.which('go') or 'go') if label=='Go ejecutable' else '');fields[label]=var
        tk.Label(win,text=label).grid(row=row,column=0)
        tk.Entry(win,textvariable=var,width=85).grid(row=row,column=1,sticky='ew')
        def browse(v=var,label=label):
            value=filedialog.askopenfilename() if label in ['Go ejecutable','Perfil JSON'] else filedialog.askdirectory()
            if value:
                if label=='Destino nuevo':value=str(Path(value)/('ME1-SD-'+time.strftime('%Y%m%d-%H%M%S')))
                v.set(value)
        tk.Button(win,text='Examinar...',command=browse).grid(row=row,column=2)
    tk.Label(win,text=SHADERS,wraplength=850).grid(row=4,columnspan=3)
    bar=ttk.Progressbar(win,mode='indeterminate');bar.grid(row=5,columnspan=3,sticky='ew')
    text=tk.Text(win,wrap='word');text.grid(row=7,columnspan=3,sticky='nsew')
    def start(resources_only=False):
        nonlocal job
        if job:return
        try:profile=load_profile(fields['Perfil JSON'].get())
        except Exception as exc:text.insert('end',str(exc)+'\n');return
        job=Job(events.put);job.profile=profile;job.backend=profile['backend'];bar.start()
        def worker():
            try:
                if resources_only:
                    if os.name=='nt':
                        result=subprocess.run(['wsl','-d','Ubuntu','--','python3',job.backend,'--cli','--check-resources','--config',subprocess.check_output(['wsl','-d','Ubuntu','--','wslpath','-a',Path(fields['Perfil JSON'].get()).as_posix()],text=True).strip()],capture_output=True,text=True)
                        events.put(result.stdout+result.stderr);require(result.returncode==0,'Validación de recursos fallida')
                    else:job.validate_resources()
                    events.put('Recursos validados; NO se ha generado paquete')
                else:job.prepare(fields['Dump'].get(),fields['Destino nuevo'].get(),profile['resources'],fields['Go ejecutable'].get(),profile['receipt'])
            except Exception as exc:events.put(str(exc))
            finally:events.put(None)
        threading.Thread(target=worker,daemon=True).start()
    tk.Button(win,text='Preparar paquete',command=start).grid(row=6,column=0)
    tk.Button(win,text='Cancelar',command=lambda:job.cancel.set() if job else None).grid(row=6,column=1)
    tk.Button(win,text='Validar recursos (sin paquete)',command=lambda:start(True)).grid(row=6,column=2)
    def poll():
        nonlocal job
        while not events.empty():
            event=events.get()
            if event is None:job=None;bar.stop()
            else:text.insert('end',str(event)+'\n');text.see('end')
        win.after(100,poll)
    def close():
        if job:job.cancel.set();events.put('Cancelando; espere a que termine el backend')
        else:win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);win.columnconfigure(1,weight=1);win.rowconfigure(7,weight=1);poll();win.mainloop()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--cli',action='store_true');ap.add_argument('--config');ap.add_argument('--check-resources',action='store_true');ap.add_argument('--dump');ap.add_argument('--destination');ap.add_argument('--go',default='go');a=ap.parse_args()
    if not a.cli:gui();return 0
    try:
        require(a.config,'--config requerido');profile=load_profile(a.config)
        if os.name=='nt' and a.check_resources:
            linux=subprocess.check_output(['wsl','-d','Ubuntu','--','wslpath','-a',Path(a.config).as_posix()],text=True).strip()
            return subprocess.call(['wsl','-d','Ubuntu','--','python3',profile['backend'],'--cli','--check-resources','--config',linux])
        job=Job(lambda t:print(t,flush=True));job.profile=profile;job.backend=profile['backend']
        if a.check_resources:job.validate_resources();return 0
        require(a.dump and a.destination,'--dump y --destination requeridos')
        signal.signal(signal.SIGTERM,lambda *_:job.cancel.set());signal.signal(signal.SIGINT,lambda *_:job.cancel.set())
        job.prepare(a.dump,a.destination,profile['resources'],a.go,profile['receipt']);return 0
    except Cancelled:return 130
    except (Blocked,OSError,ValueError,KeyError) as exc:print('BLOQUEADO:',exc,flush=True);return 2

if __name__=='__main__':sys.exit(main())
