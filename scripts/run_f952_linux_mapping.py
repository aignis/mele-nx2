"""Run the private mapping stage after verifying E2's reviewed functional probe."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

PROBE_SHA256 = '78cc3a51d7619e837e00a93cfbc5af1da737626f2cf3b2f3d895e5f88d51276d'

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--executable', type=Path, required=True)
    p.add_argument('--probe-log', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    probe = a.probe_log.read_bytes()
    if hashlib.sha256(probe).hexdigest() != PROBE_SHA256:
        raise RuntimeError('E2 functional probe evidence changed; review required')
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    command = [str(a.executable.resolve()), '--reviewed-e2-device-probe']
    with (out/'stdout.log').open('w') as stdout, (out/'stderr.log').open('w') as stderr:
        result = subprocess.run(command, cwd=out, stdout=stdout, stderr=stderr, timeout=180)
    log = (out/'stdout.log').read_text()
    mapping_completed = 'MAPPING_STAGE_ONLY visual_cases=0 readbacks=0 png=0' in log
    inputs = [Path(__file__), a.executable, a.probe_log, out/'stdout.log', out/'stderr.log']
    report = dict(command=command, cwd=str(out), exit=result.returncode,
                  mapping_completed=mapping_completed, visual_pass=False,
                  scope='mapping stage only; code 2 deliberately does not claim visual PASS',
                  files=[dict(path=str(x.resolve()), sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in inputs])
    (out/'result.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in ['exit', 'mapping_completed', 'visual_pass']}))
    raise SystemExit(0 if mapping_completed and result.returncode == 2 else 1)

if __name__ == '__main__':
    main()
