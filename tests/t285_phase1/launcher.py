#!/usr/bin/env python3
"""Windows controller for the WSL T285 runner. Python/Tk and WSL are external."""
import argparse,json,os,queue,subprocess,threading,time
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox

def linux_path(path):
    p=Path(path).resolve()
    drive=p.drive
    if len(drive)!=2 or drive[1]!=':':raise ValueError('Use a local Windows drive, not a network path')
    return '/mnt/'+drive[0].lower()+p.as_posix()[2:]

def command(repo,resources,game,output,mode,pad_script="20-21:0x8+60-61:0x4000+100-101:0x4000",timeout=2400):
    if not repo.startswith('/home/'):raise ValueError('Select a Linux /home/... worktree')
    out=linux_path(output)
    return ['wsl.exe','-d','Ubuntu','--','python3',repo+'/tests/t285_phase1/run.py',out,
            '--resources',linux_path(resources),'--game',linux_path(game),'--mode',mode,
            '--stop-file',out+'/stop.request','--timeout',str(timeout),'--pad-script',pad_script]

class App:
    def __init__(self,root):
        self.root=root;self.proc=None;self.events=queue.Queue();self.output=None;self.image=None;self.last_image=None;self.closing=False;self.stop_pending=False;self.result=None;self.log_offset=0;self.log_tail=""
        root.title('T285 ? QEMU / Vulkan');root.geometry('1040x760')
        self.values={}
        fields=[('repo','Worktree WSL','/home/icasula/e2-t721-pc-runtime'),('resources','Recibo de recursos (.json)',''),('game','Carpeta ME1',''),('output','Carpeta de resultados',str(Path.home()/'T285-runs'))]
        for row,(key,label,default) in enumerate(fields):
            ttk.Label(root,text=label).grid(row=row,column=0,sticky='w',padx=8,pady=4)
            var=tk.StringVar(value=default);self.values[key]=var
            ttk.Entry(root,textvariable=var,width=85).grid(row=row,column=1,sticky='ew')
            if key!='repo':ttk.Button(root,text='Seleccionar',command=lambda k=key:self.browse(k)).grid(row=row,column=2,padx=8)
        self.mode=tk.StringVar(value='real')
        ttk.Combobox(root,textvariable=self.mode,values=['real','oom'],state='readonly').grid(row=4,column=0)
        ttk.Label(root,text='OOM: RLIMIT_AS 9 600 000 000 B para QEMU + guest + renderer; no equivale a Horizon.').grid(row=4,column=1,columnspan=2,sticky='w')
        self.pad_script=tk.StringVar(value='20-21:0x8+60-61:0x4000+100-101:0x4000')
        self.timeout=tk.IntVar(value=2400)
        ttk.Label(root,text='Entrada guest (segundos desde primera lectura)').grid(row=5,column=0,sticky='w')
        ttk.Entry(root,textvariable=self.pad_script).grid(row=5,column=1,sticky='ew')
        ttk.Spinbox(root,from_=1,to=86400,textvariable=self.timeout,width=8).grid(row=5,column=2)
        bar=ttk.Frame(root);bar.grid(row=6,column=0,columnspan=3,sticky='ew',pady=8)
        self.start_button=ttk.Button(bar,text='Arrancar',command=self.start);self.start_button.pack(side='left',padx=8)
        self.stop_button=ttk.Button(bar,text='Detener',command=self.stop,state='disabled');self.stop_button.pack(side='left')
        self.status=tk.StringVar(value='Seleccione juego y recibo del banco Vulkan real. WSL Ubuntu y Python/Tk externos.')
        ttk.Label(bar,textvariable=self.status).pack(side='left',padx=12)
        self.progress=ttk.Progressbar(root,mode='indeterminate');self.progress.grid(row=7,column=0,columnspan=3,sticky='ew')
        self.preview=ttk.Label(root,text='Imagen: esperando salida PNG/PPM del renderer');self.preview.grid(row=8,column=0,columnspan=3,sticky='nsew')
        self.logs=tk.Text(root,height=12,state='disabled');self.logs.grid(row=9,column=0,columnspan=3,sticky='nsew')
        root.columnconfigure(1,weight=1);root.rowconfigure(8,weight=1);root.rowconfigure(9,weight=1)
        root.protocol('WM_DELETE_WINDOW',self.close);root.after(200,self.poll)
    def browse(self,key):
        value=filedialog.askopenfilename(filetypes=[('Recibo JSON','*.json')]) if key=='resources' else filedialog.askdirectory()
        if value:self.values[key].set(value)
    def log(self,line):
        self.logs.configure(state='normal');self.logs.insert('end',line);
        if int(self.logs.index('end-1c').split('.')[0])>5000:self.logs.delete('1.0','1000.0')
        self.logs.see('end');self.logs.configure(state='disabled')
    def start(self):
        if self.proc is not None:return
        try:
            values={k:v.get().strip() for k,v in self.values.items()}
            for key in ['resources','game']:
                if not Path(values[key]).exists():raise ValueError('Falta '+key)
            base=Path(values['output']);base.mkdir(parents=True,exist_ok=True)
            self.output=base/(time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns()%1000000))
            cmd=command(values['repo'],values['resources'],values['game'],self.output,self.mode.get(),self.pad_script.get(),self.timeout.get())
            self.output.parent.mkdir(parents=True,exist_ok=True)
            self.proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.log_offset=0;self.stop_pending=False;self.result=None;self.last_image=None;self.status.set('Ejecutando '+self.mode.get());self.start_button.configure(state='disabled');self.stop_button.configure(state='normal');self.progress.start()
            def collect(proc):
                for line in proc.stdout:self.events.put(line)
                self.events.put(('exit',proc.wait()))
            threading.Thread(target=collect,args=(self.proc,),daemon=True).start()
        except Exception as exc:messagebox.showerror('T285',str(exc))
    def stop(self):
        if self.proc is not None and self.output:
            self.stop_pending=True
            if self.output.exists():
                (self.output/'stop.request').touch();self.status.set('Parando; esperando limpieza del runner')
            else:self.status.set('Parada pendiente de inicializaci?n')
    def poll(self):
        try:
            while True:
                item=self.events.get_nowait()
                if isinstance(item,tuple):
                    self.status.set('Proceso finalizado: '+str(item[1]));self.stop_pending=False;self.proc=None;self.progress.stop();self.start_button.configure(state='normal');self.stop_button.configure(state='disabled')
                    if self.output and (self.output/'result.json').exists():
                        self.result=json.loads((self.output/'result.json').read_text());self.log(json.dumps(self.result,indent=2)+'\n')
                    if self.closing:self.root.destroy();return
                else:self.log(item)
        except queue.Empty:pass
        if self.output and self.output.exists():
            if self.stop_pending:(self.output/'stop.request').touch()
            qlog=self.output/'qemu.log'
            if qlog.exists():
                try:
                    with qlog.open('rb') as stream:
                        stream.seek(self.log_offset);chunk=stream.read(128*1024);self.log_offset=stream.tell()
                    if chunk:self.log(chunk.decode('utf-8',errors='replace'))
                except OSError:pass
            # Display existing readback files; do not synthesize or replay a separate frame.
            files=list(self.output.rglob('*.png'))+list(self.output.rglob('*.ppm'))
            if files:
                latest=max(files,key=lambda p:p.stat().st_mtime_ns);stamp=(str(latest),latest.stat().st_mtime_ns)
                if stamp!=self.last_image:
                    try:
                        img=tk.PhotoImage(file=str(latest));scale=max(1,(img.width()+799)//800,(img.height()+399)//400)
                        self.image=img.subsample(scale);self.preview.configure(image=self.image,text='');self.last_image=stamp
                    except (tk.TclError,OSError):pass # readback may still be writing
        self.root.after(300,self.poll)
    def close(self):
        if self.proc is None:self.root.destroy()
        else:self.closing=True;self.stop()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',type=Path);args=parser.parse_args()
    root=tk.Tk();app=App(root)
    if args.self_test:
        root.update();args.self_test.write_text(json.dumps({'gui_opened':True,'tk':tk.TkVersion,'windows':os.name=='nt','runtime_started':False}));root.destroy()
    else:root.mainloop()
if __name__=='__main__':main()
