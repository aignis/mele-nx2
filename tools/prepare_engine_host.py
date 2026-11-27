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
