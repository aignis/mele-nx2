"""Desktop frontend for the unchanged, published T587 preparation engine."""
import argparse
import hashlib
import signal
import struct
import tarfile
import uuid
import importlib
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog

REVISION = "46d1fcaa1bde5d9cdfa7d3a20b67b9793fe6a6d5"

def engine(root):
    root = Path(root).resolve()
    state = json.loads((root / "source.json").read_text(encoding="utf-8"))
    if state["revision"] != REVISION:
        raise ValueError("Seleccione la exportación publicada del motor 46d1fcaa")
    sys.path.insert(0, str(root / "tools"))
    module = importlib.import_module("prepare_sd")
    if module.ROOT != root:
        raise ValueError("Reinicie la aplicación para cambiar de motor")
    module.Job().digest(root / "tools/prepare_sd.py")
    native = importlib.import_module("prepare_sd_native")
    native.source_state(module.Job(), root)
    return module

def launch():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", help="Exportación Windows del motor 46d1fcaa")
    ap.add_argument("--smoke", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--python", help="python.exe externo para el motor CLI")
    args, cli = ap.parse_known_args()
    if cli:
        if not args.engine: ap.error("--engine requerido para CLI")
        module = engine(args.engine)
        if not args.python: ap.error("--python requerido para CLI")
        sys.executable = args.python
        sys.argv = [str(module.ROOT / "tools/prepare_sd.py"), *cli]
        return module.main()
    win = tk.Tk()
    win.title("ME1 · Preparar tarjeta SD")
    win.geometry("1000x800"); win.minsize(850, 700)
    style = ttk.Style(win); style.theme_use("clam")
    style.configure("TFrame", background="#f3f5f8")
    style.configure("TLabel", background="#f3f5f8", foreground="#202b40", font=("Segoe UI", 10))
    style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"))
    style.configure("TButton", padding=7)
    outer = ttk.Frame(win, padding=24); outer.pack(fill="both", expand=True)
    ttk.Label(outer, text="Prepara Mass Effect 1", style="Title.TLabel").pack(anchor="w")
    ttk.Label(outer, text="Paquete SD verificado · tus archivos originales se conservan").pack(anchor="w", pady=(0, 12))
    ttk.Label(outer, text="Edición soportada: CUSA19500 A0100 · ME1/LTCG-BioGame.elf. Otras ediciones se rechazan.").pack(anchor="w")
    ttk.Label(outer, text="Shaders: compilación en consola. Precarga offline pendiente; vkpc no es una caché portable.").pack(anchor="w", pady=(0, 12))
    form = ttk.Frame(outer); form.pack(fill="x"); form.columnconfigure(1, weight=1)
    fields = {}; controls = []
    names = ["Juego (dump)", "Destino nuevo", "Motor exportado", "Python Windows", "Go Windows", "Perfil de backend JSON"]
    for row, name in enumerate(names):
        ttk.Label(form, text=name).grid(row=row, column=0, sticky="w", pady=5)
        var = tk.StringVar(value=args.engine or "" if name == "Motor exportado" else "")
        fields[name] = var
        entry = ttk.Entry(form, textvariable=var); entry.grid(row=row, column=1, sticky="ew", padx=10); controls.append(entry)
        def browse(name=name, var=var):
            path = filedialog.askdirectory() if name in names[:3] else filedialog.askopenfilename()
            if path:
                if name == "Destino nuevo": path = str(Path(path) / "ME1-SD")
                var.set(path)
        button = ttk.Button(form, text="Elegir…", command=browse); button.grid(row=row, column=2); controls.append(button)
    ttk.Label(outer, text="Requiere Python y Go Windows; Ubuntu WSL, corpus B1, SDK y toolchains externos.\nEl perfil configura sus rutas Linux. El ejecutable no contiene estos recursos.", wraplength=900).pack(anchor="w", pady=12)
    status = tk.StringVar(value="1 · Selecciona el juego, un destino nuevo y las dependencias")
    ttk.Label(outer, textvariable=status).pack(anchor="w")
    bar = ttk.Progressbar(outer, maximum=6); bar.pack(fill="x", pady=8)
    actions = ttk.Frame(outer); actions.pack(fill="x")
    log = tk.Text(outer, height=12, bg="#172033", fg="#e4eaf5", font=("Consolas", 10), wrap="word", state="disabled")
    log.pack(fill="both", expand=True, pady=(12, 0))
    events = queue.Queue(); current = [None]; cancel_flag = threading.Event()
    def worker(check, values):
        try:
            module = engine(values["Motor exportado"])
            # Native stages invoke Python subprocesses; keep the validated external interpreter.
            python = values["Python Windows"]
            if not Path(python).is_file(): raise ValueError("Selecciona python.exe Windows")
            subprocess.run([python, "-c", "import sys; assert sys.version_info >= (3,9)"], check=True, capture_output=True)
            if not shutil.which(values["Go Windows"]): raise ValueError("Go Windows no disponible")
            subprocess.run([values["Go Windows"], "version"], check=True, capture_output=True)
            module.sys.executable = python
            job = module.Job(events.put); job.cancel = cancel_flag; current[0] = job; job.check()
            job.profile = module.load_profile(values["Perfil de backend JSON"]); job.backend = job.profile["backend"]
            if check:
                job.stage = Path(os.environ.get("TEMP", "."))
                # Reuse cancellable process handling; log files live in an isolated directory.
                import tempfile
                with tempfile.TemporaryDirectory(prefix="me1-check-") as folder:
                    job.stage = Path(folder)
                    profile = subprocess.check_output(["wsl", "-d", "Ubuntu", "--", "wslpath", "-a", Path(values["Perfil de backend JSON"]).resolve().as_posix()], text=True).strip()
                    job.run(["wsl", "-d", "Ubuntu", "--", "python3", job.backend, "--cli", "--check-resources", "--config", profile], module.ROOT)
                    events.put((job.stage / "commands.log").read_text(encoding="utf-8", errors="replace"))
                events.put("PASS requisitos: Python, Go, WSL y recursos sellados verificados")
            else:
                job.prepare(values["Juego (dump)"], values["Destino nuevo"], job.profile["resources"], values["Go Windows"], job.profile["receipt"])
                events.put("PASS paquete completo")
        except Exception as exc: events.put("ERROR / CANCELACIÓN: " + str(exc))
        finally: events.put(None)
    def start(check):
        if thread[0] and thread[0].is_alive(): return
        cancel_flag.clear()
        status.set("Comprobando requisitos…" if check else "Preparando paquete…")
        for c in controls: c.configure(state="disabled")
        thread[0] = threading.Thread(target=worker, args=(check, {k:v.get() for k,v in fields.items()}), daemon=True); thread[0].start()
    thread = [None]
    ttk.Button(actions, text="Comprobar requisitos", command=lambda:start(True)).pack(side="left")
    ttk.Button(actions, text="Preparar paquete", command=lambda:start(False)).pack(side="left", padx=8)
    def cancel():
        cancel_flag.set()
        status.set("Cancelando; esperando confirmación del motor…")
    ttk.Button(actions, text="Cancelar", command=cancel).pack(side="right")
    def poll():
        while not events.empty():
            event = events.get()
            if event is None:
                current[0] = None
                for c in controls: c.configure(state="normal")
                if not status.get().startswith("PASS"): status.set("Operación terminada · consulta el registro")
            else:
                match = re.match(r"([1-6])/6", event)
                if match: bar["value"] = int(match[1]); status.set(event)
                if event.startswith("PASS"): status.set(event)
                log.configure(state="normal"); log.insert("end", event + "\n"); log.see("end"); log.configure(state="disabled")
        win.after(100, poll)
    def close():
        if thread[0] and thread[0].is_alive(): cancel()
        else: win.destroy()
    win.protocol("WM_DELETE_WINDOW", close)
    poll()
    if args.smoke: win.after(600, win.destroy)
    win.mainloop(); return 0

if __name__ == "__main__":
    raise SystemExit(launch())
