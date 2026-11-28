"""Exercise the existing GUI on an actual completed readback; starts no runtime."""
import argparse,importlib.util,json,tkinter as tk
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('capture_dir',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
spec=importlib.util.spec_from_file_location('launcher',Path(__file__).with_name('launcher.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
root=tk.Tk();app=module.App(root);app.output=a.capture_dir;app.poll();root.update()
assert app.last_image and app.image and app.preview.cget('image')
a.output.write_text(json.dumps(dict(displayed=app.last_image[0],width=app.image.width(),height=app.image.height(),runtime_started=app.proc is not None),indent=2));root.destroy()
