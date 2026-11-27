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
import time
import tkinter as tk
from tkinter import ttk, filedialog

# WSL emits UTF-8 even when Windows uses a legacy ANSI codepage.
# Apply at the frontend boundary, including calls made by the sealed engine.
_native_check_output = subprocess.check_output
def wsl_check_output(*args, **kwargs):
    command = args[0] if args else kwargs.get("args", [])
    if command and str(command[0]).lower() in {"wsl", "wsl.exe"} and (kwargs.get("text") or kwargs.get("universal_newlines")):
        kwargs.setdefault("encoding", "utf-8")
    return _native_check_output(*args, **kwargs)
subprocess.check_output = wsl_check_output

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
    ap.add_argument("--gui-test", help=argparse.SUPPRESS)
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
    prepare_button = ttk.Button(actions, text="Preparar paquete", command=lambda:start(False))
    prepare_button.pack(side="left", padx=8)
    def cancel():
        cancel_flag.set()
        status.set("Cancelando; esperando confirmación del motor…")
    cancel_button = ttk.Button(actions, text="Cancelar", command=cancel)
    cancel_button.pack(side="right")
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
    if args.gui_test:
        # Drive the actual widgets and engine. No process or preparation is mocked.
        spec = json.loads(Path(args.gui_test).read_text(encoding="utf-8"))
        for key, value in spec["fields"].items(): fields[key].set(value)
        tracked = []; original_popen = subprocess.Popen
        def observed_popen(*a, **kw):
            process = original_popen(*a, **kw)
            tracked.append(process)
            return process
        subprocess.Popen = observed_popen
        began = time.monotonic(); cancellation = [None]; target = [None]
        def drive():
            job = current[0]
            if cancellation[0] is None:
                # Cancel only after the real Go child has started imagepack.
                live = [p for p in tracked if p.poll() is None and isinstance(p.args, (list, tuple)) and len(p.args)>1 and p.args[1] == "run"]
                if live:
                    target[0] = live[0]; cancellation[0] = time.monotonic()
                    cancel_button.invoke()
                elif time.monotonic()-began > 180:
                    cancellation[0] = time.monotonic(); cancel_button.invoke()
            elif not thread[0].is_alive():
                partial = list(Path(fields["Destino nuevo"].get()).parent.glob(".prepare-*"))
                report = {"gui_driven": True, "real_engine": True,
                    "cancel_seconds": time.monotonic()-cancellation[0],
                    "target_pid": target[0].pid if target[0] else None,
                    "target_returncode": target[0].poll() if target[0] else None,
                    "children": [{"pid":p.pid,"rc":p.poll(),"args":list(map(str,p.args))} for p in tracked],
                    "partial_staging": list(map(str,partial)),
                    "final_exists": Path(fields["Destino nuevo"].get()).exists(),
                    "log": log.get("1.0", "end")}
                Path(spec["result"]).write_text(json.dumps(report,indent=2),encoding="utf-8")
                subprocess.Popen = original_popen
                win.destroy(); return
            elif time.monotonic()-cancellation[0] > 60:
                Path(spec["result"]).write_text(json.dumps({"error":"Cancellation exceeded 60 seconds"}),encoding="utf-8")
                # Keep waiting for cooperative shutdown; never abandon the worker.
            win.after(50,drive)
        win.after(100,lambda:prepare_button.invoke())
        win.after(150,drive)
    if args.smoke: win.after(600, win.destroy)
    win.mainloop(); return 0

def main():
    try:
        return launch()
    except Exception as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
