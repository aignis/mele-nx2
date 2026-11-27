#!/usr/bin/env python3
"""Windows GUI / CLI ME1 SD preparer, T583.

GUI: scripts/prepare-sd.cmd
CLI: scripts/prepare-sd.cmd --cli --dump V:/path/to/dump --destination V:/new/package
     --go "C:/Program Files/Go/bin/go.exe"
Resources only: --cli --check-resources (does not generate a package).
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
RESOURCE = '/home/icasula/e2-integration-me1'
RECEIPT = '/home/icasula/nro-staging-20261127/54-phase3-ME1.delivery.json'
RECEIPT_SHA = 'b725de8a181bb8dcc71c80806b6608b76783605d2ec4ccb6f44c8a31d7bdfaf3'
SHADERS = 'Shaders: compilaci?n en consola; vkpc depende de dispositivo/driver/build. Sin precarga offline ni copia de caches.'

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
        # File output avoids pipe deadlocks and keeps cancellation responsive.
        with (self.stage/'commands.log').open('ab') as log:
            proc=subprocess.Popen(list(map(str,argv)),cwd=cwd,stdout=log,stderr=subprocess.STDOUT,env=getattr(self,'env',None),**({'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}))
            try:
                while proc.poll() is None:
                    self.check(); time.sleep(.1)
            except BaseException:
                if os.name=='nt':
                    if argv[0]=='wsl':
                        (self.stage/'cancel.request').touch(); proc.wait(timeout=30)
                    else:subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                else:os.killpg(proc.pid, signal.SIGTERM)
                try: proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL); proc.wait()
                raise
        require(proc.returncode==0, 'Etapa fallida; consultar commands.log')
    def validate_resources(self, receipt=RECEIPT):
        receipt=linux_path(receipt)
        require(self.digest(receipt)==RECEIPT_SHA, 'Recibo NRO54 no acreditado')
        seal=json.loads(receipt.read_text())
        require(seal['check_nro']=='PASS' and seal['run_link']=='PASS' and seal['qemu']['status']=='PASS', 'Barreras incompletas')
        for name,expected in seal['evidence_sha256'].items():
            require(self.digest(linux_path(name))==expected, 'Evidencia alterada: '+name)
        require(self.digest(linux_path(seal['path']))==seal['sha256'], 'NRO alterado')
        require(self.digest(linux_path(seal['elf']))==seal['elf_sha256'], 'ELF alterado')
        resource=Path(RESOURCE)
        verification=json.loads((resource/'out/t579-qemu/corpus-verification.json').read_text())
        require(len(verification['objects'])==466, 'Corpus no contiene 466 objetos')
        corpus=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects')
        for entry in verification['objects']:
            require(self.digest(corpus/entry['name'])==entry['b1_sha256'], 'Corpus B1 alterado: '+entry['name'])
        self.say('PASS recursos sellados NRO54: evidencia, NRO, ELF y 466 objetos B1; sin regenerar corpus')
        return seal

    def prepare(self, dump, destination, resources=RESOURCE, go='go', receipt=RECEIPT):
        if os.name=='nt':
            from prepare_sd_native import prepare_windows
            return prepare_windows(self,dump,destination,resources,go,receipt)
        self.check()
        dump=linux_path(dump); destination=linux_path(destination); resources=linux_path(resources)
        receipt=linux_path(receipt)
        require(dump.is_dir() and (dump/'ME1').is_dir(), 'Seleccionar ra?z del dump con carpeta ME1')
        require(not destination.is_relative_to(dump) and not dump.is_relative_to(destination), 'Destino solapado con dump')
        require(not destination.is_relative_to(resources) and not resources.is_relative_to(destination), 'Destino solapado con recursos')
        require(not destination.exists(), 'Destino debe ser nuevo; no se sobrescribe')
        require(destination.parent.is_dir(), 'La carpeta padre del destino debe existir')
        require(not destination.is_relative_to('/home/icasula/me1-permanent'), 'Corpus permanente protegido')
        for ancestor in [destination.parent,*destination.parent.parents]:
            require(not (ancestor/'.git').exists(), 'Staging debe quedar fuera de repositorios')
        require(not any('cache' in part.lower() or part.startswith('nro-staging') for part in destination.parts), 'Staging no puede usar caches ni candidatos')
        self.stage=destination.parent/('.prepare-'+uuid.uuid4().hex)
        self.stage.mkdir()
        self.log=(self.stage/'prepare.log').open('w',encoding='utf-8')
        report={'status':'in_progress','shaders':SHADERS,'blocked_stages':[
            'Regeneraci?n lift/B1 y enlace de ediciones nuevas: sin receta portable acreditada; no se ejecuta ps4-recomp.exe ni assemble-lift.ps1'], 'files':{}}
        try:
            self.say(SHADERS)
            self.say('1/6 Validando dump y dependencias')
            eboot=dump/'ME1/LTCG-BioGame.elf'; require(eboot.is_file() and not eboot.is_symlink(),'Falta eboot.bin regular')
            files=[]
            for f in sorted((dump/'ME1').rglob('*')):
                self.check(); require(not f.is_symlink(),'Enlaces en dump no admitidos: '+str(f))
                if f.is_file():
                    rel=f.relative_to(dump/'ME1')
                    if any(x.lower() in {'me2','me3','eboot.bin','vkpc.bin','t8-cache','launcher'} for x in rel.parts): continue
                    require('\t' not in str(rel) and '\n' not in str(rel), 'Nombre no representable en filelist')
                    files.append((f,rel))
            require(files,'ME1 vac?o')
            total=sum(f.stat().st_size for f,_ in files)+eboot.stat().st_size*4+512*1024*1024
            require(shutil.disk_usage(destination.parent).free>=total,'Espacio insuficiente (datos + temporales + 512 MiB)')
            require(shutil.which(go) is not None,'Go no disponible; seleccionar ejecutable Go Linux')
            for n in ['tools/extract_self.py','tools/gen_filelist.py','tools/verify_guest_package.py','loader/go.mod']:
                require((resources/n).is_file(),'Falta dependencia '+n)
            canonical=self.stage/'canonical.elf'
            with eboot.open('rb') as f: magic=f.read(4)
            report['eboot_sha256']=self.digest(eboot)
            self.say('2/6 Extrayendo ELF can?nico')
            if magic==b'\x7fELF': self.copy(eboot,canonical)
            else: self.run([sys.executable,resources/'tools/extract_self.py',eboot,canonical,'--json'],resources)
            report['canonical_sha256']=self.digest(canonical)
            self.say('3/6 Generando y verificando imagen guest')
            package=self.stage/'guest'
            self.run([go,'run','./cmd/imagepack','-out',package,canonical],resources/'loader')
            self.run([sys.executable,resources/'tools/verify_guest_package.py',canonical,package,'--report',self.stage/'verification.json'],resources)
            self.run([sys.executable,resources/'tools/gen_filelist.py',dump/'ME1',self.stage/'filelist.txt'],resources)
            self.say('4/6 Verificando barreras selladas NRO54/B1')
            require(self.digest(receipt)==RECEIPT_SHA,'Recibo NRO54 no acreditado')
            seal=self.validate_resources(receipt); report['receipt_sha256']=RECEIPT_SHA
            require(seal['check_nro']=='PASS' and seal['run_link']=='PASS' and seal['qemu']['status']=='PASS' and seal['permanent_466_sha_verified'],'Barreras de entrega no superadas')
            # Recheck every sealed evidence input, including QEMU, ISA and recipes.
            for name,expected in seal['evidence_sha256'].items():
                self.check(); require(self.digest(linux_path(name))==expected,'Evidencia alterada: '+name)
            image_meta=json.loads((Path(RESOURCE)/'out/t579-qemu/gate-build.json').read_text())
            image_hash=self.digest(package/'image.bin')
            require(image_hash==image_meta['image_sha256'],'Edici?n/imagen incompatible con B1/NRO54; lift y enlace bloqueados')
            require(self.digest(self.stage/'filelist.txt')=='6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d','Filelist incompatible con NRO54; necesita enlace validado nuevo')
            nro=linux_path(seal['path']); require(self.digest(nro)==seal['sha256'],'NRO alterado')
            with nro.open('rb') as f: header=f.read(0x60)
            require(header[0x10:0x14]==b'NRO0' and header[0x40:0x50].hex()==seal['build_id'],'Identidad NRO incorrecta')
            report['source_commit']=seal['source_commit']; report['build_id']=seal['build_id']
            self.say('5/6 Copiando SD aislada')
            sd=self.stage/'sd'
            pairs=[(nro,Path('switch')/nro.name),(package/'image.bin',Path('me1/guest_image.bin'))]
            pairs += [(f,Path('me1/ME1')/rel) for f,rel in files]
            for i,(src,rel) in enumerate(pairs):
                report['files'][rel.as_posix()]={'sha256':self.copy(src,sd/rel),'bytes':src.stat().st_size}
                self.say(f'Copiado {i+1}/{len(pairs)}: {rel}')
            self.check(); self.say('6/6 Paquete SD preparado; sin FTP')
            report['status']='ready_sealed_nro54'; self.finish(report)
            self.stage.rename(destination)
            return destination
        except BaseException as exc:
            report['status']='cancelled' if isinstance(exc,Cancelled) else 'blocked'
            report['error']=str(exc); self.say(report['status']+': '+str(exc)); self.finish(report)
            raise
    def finish(self, report):
        (self.stage/'provenance.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        self.log.close(); self.log=None

def gui():
    import tkinter as tk
    from tkinter import filedialog,ttk
    win=tk.Tk(); win.title('Preparador ME1 SD ? T583'); win.geometry('900x620')
    events=queue.Queue(); job=None
    fields={}
    defaults={'Dump':'','Destino nuevo':'','Recursos Linux':RESOURCE,'Go ejecutable':(shutil.which('go') or 'go'),'Recibo Linux':RECEIPT,'Backend Linux':'/home/icasula/e2-t583-prepare-gui/tools/prepare_sd.py'}
    for row,(label,value) in enumerate(defaults.items()):
        tk.Label(win,text=label).grid(row=row,column=0,sticky='w')
        var=tk.StringVar(value=value); fields[label]=var
        tk.Entry(win,textvariable=var,width=85).grid(row=row,column=1,sticky='ew')
        def browse(v=var):
            value=(filedialog.askopenfilename() if v in [fields.get('Go ejecutable'),fields.get('Recibo Linux'),fields.get('Backend Linux')] else filedialog.askdirectory())
            if value:
                if v is fields.get('Destino nuevo'):value=str(Path(value)/'ME1-SD-')+time.strftime('%Y%m%d-%H%M%S')
                v.set(value)
        tk.Button(win,text='Carpeta?',command=browse).grid(row=row,column=2)
    tk.Label(win,text=SHADERS,wraplength=850).grid(row=6,columnspan=3)
    bar=ttk.Progressbar(win,mode='indeterminate');bar.grid(row=7,columnspan=3,sticky='ew')
    text=tk.Text(win,wrap='word');text.grid(row=9,columnspan=3,sticky='nsew')
    def start():
        nonlocal job
        if job is not None:return
        values=[v.get() for v in fields.values()];job=Job(events.put);job.backend=values[5];start_button.config(state='disabled');bar.start()
        def worker():
            try:
                job.prepare(*values[:5])
            except Exception as exc:events.put(str(exc))
            finally:events.put(None)
        threading.Thread(target=worker,daemon=True).start()
    start_button=tk.Button(win,text='Preparar',command=start);start_button.grid(row=8,column=0)
    tk.Button(win,text='Cancelar',command=lambda: job.cancel.set() if job else None).grid(row=8,column=1)
    def validate_only():
        nonlocal job
        if job is not None:return
        values=[v.get() for v in fields.values()];job=Job(events.put);bar.start();start_button.config(state='disabled')
        def worker():
            try:
                if os.name=='nt':
                    result=subprocess.run(['wsl','-d','Ubuntu','--','python3',values[5],'--cli','--check-resources','--receipt',values[4]],capture_output=True,text=True)
                    events.put(result.stdout+result.stderr)
                else:job.validate_resources(values[4])
                events.put('Validaci?n de recursos terminada; NO genera paquete SD')
            except Exception as exc:events.put(str(exc))
            finally:events.put(None)
        threading.Thread(target=worker,daemon=True).start()
    tk.Button(win,text='Validar recursos (sin paquete)',command=validate_only).grid(row=8,column=2)
    def poll():
        nonlocal job
        while not events.empty():
            event=events.get()
            if event is None:job=None;bar.stop();start_button.config(state='normal')
            else:text.insert('end',str(event)+'\n');text.see('end')
        win.after(100,poll)
    def close():
        if job:job.cancel.set();events.put('Cancelando; cierre disponible al terminar')
        else:win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);win.columnconfigure(1,weight=1);win.rowconfigure(9,weight=1);poll();win.mainloop()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--cli',action='store_true')
    ap.add_argument('--backend',default='/home/icasula/e2-t583-prepare-gui/tools/prepare_sd.py');ap.add_argument('--check-resources',action='store_true');ap.add_argument('--dump');ap.add_argument('--destination');ap.add_argument('--resources',default=RESOURCE);ap.add_argument('--go',default='go');ap.add_argument('--receipt',default=RECEIPT)
    a=ap.parse_args()
    if not a.cli:gui();return 0
    if os.name=='nt' and a.check_resources:
        return subprocess.call(['wsl','-d','Ubuntu','--','python3',a.backend,'--cli','--check-resources','--receipt',a.receipt])

    if a.check_resources:
        try:Job().validate_resources(a.receipt);return 0
        except (Blocked,OSError,ValueError,KeyError) as exc:print('BLOQUEADO:',exc);return 2
    if not a.dump or not a.destination:ap.error('--dump y --destination requeridos')
    job=Job(lambda t:print(t,flush=True));job.backend=a.backend
    signal.signal(signal.SIGTERM,lambda *_:job.cancel.set());signal.signal(signal.SIGINT,lambda *_:job.cancel.set())
    def listen():
        for line in sys.stdin:
            if line.strip()=='cancel':job.cancel.set();return
    threading.Thread(target=listen,daemon=True).start()
    try:job.prepare(a.dump,a.destination,a.resources,a.go,a.receipt);return 0
    except Cancelled:return 130
    except (Blocked,OSError,ValueError,KeyError) as exc:print('BLOQUEADO:',exc,flush=True);return 2

if __name__=='__main__':sys.exit(main())
