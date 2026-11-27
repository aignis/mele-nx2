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
p.add_argument("--gui-test"); a = p.parse_args(); results = {}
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
    for bad in [str(Path(folder)/"motor inexistente"), folder]:
        r = subprocess.run([str(exe), "--engine", bad, "--python", a.python, "--cli"], cwd=folder, capture_output=True, timeout=30)
        assert r.returncode == 2 and b"Traceback" not in r.stderr and b"ERROR:" in r.stderr, r.stderr
    if a.gui_test:
        spec=json.loads(Path(a.gui_test).read_text(encoding="utf-8"))
        r=subprocess.run([str(exe), "--gui-test", a.gui_test], cwd=folder, capture_output=True, timeout=300)
        assert r.returncode == 0, r.stderr
        report=json.loads(Path(spec["result"]).read_text(encoding="utf-8"))
        assert report["target_pid"] and report["target_returncode"] is not None, report
        assert report["cancel_seconds"] < 60 and report["partial_staging"] and not report["final_exists"], report
        assert all(c["rc"] is not None for c in report["children"]), report
        results["gui_real_cancel"]=report
    r = subprocess.run([a.python, "-m", "unittest", "discover", "-s", str(Path(a.engine)/"tests"), "-p", "test_prepare_sd_windows.py"], cwd=folder, capture_output=True, timeout=60)
    results["cancel_and_errors"] = {"rc":r.returncode,"output":(r.stdout+r.stderr).decode("utf-8", errors="replace")}
    assert r.returncode == 0, results["cancel_and_errors"]
print(json.dumps(results, indent=2, ensure_ascii=True))
