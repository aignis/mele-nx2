"""Smoke the delivered binary outside the repository and run engine cancellation tests."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

p = argparse.ArgumentParser()
p.add_argument("--exe", required=True); p.add_argument("--engine", required=True)
p.add_argument("--python", required=True); p.add_argument("--config", required=True)
a = p.parse_args(); results = {}
with tempfile.TemporaryDirectory(prefix="ME1 espacios áé ") as folder:
    exe = Path(folder) / "Preparador á.exe"; shutil.copyfile(a.exe, exe)
    base = [str(exe), "--engine", str(Path(a.engine).resolve()), "--python", a.python]
    for name, options, expected in [
        ("open", ["--smoke"], 0),
        ("invalid", ["--cli"], 2),
        ("resources", ["--cli", "--check-resources", "--config", str(Path(a.config).resolve())], 0),
    ]:
        r = subprocess.run(base + options, cwd=folder, capture_output=True, timeout=300)
        results[name] = {"rc":r.returncode, "output":(r.stdout+r.stderr).decode("utf-8", errors="replace")}
        assert r.returncode == expected, results[name]
    r = subprocess.run([a.python, "-m", "unittest", "discover", "-s", str(Path(a.engine)/"tests"), "-p", "test_prepare_sd_windows.py"], cwd=folder, capture_output=True, timeout=60)
    results["cancel_and_errors"] = {"rc":r.returncode,"output":(r.stdout+r.stderr).decode("utf-8", errors="replace")}
    assert r.returncode == 0, results["cancel_and_errors"]
print(json.dumps(results, indent=2, ensure_ascii=True))
