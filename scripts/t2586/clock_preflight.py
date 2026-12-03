"""Record Thor's clock-control gate. No workload, root, or DVFS benchmark.

Writing the currently selected governor back is the only write attempted.
It cannot fix frequencies; a denied write provides a concrete permission error.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess

ADB = 'C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
SERIAL = 'ff1a3e43'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    commands = [
        'id; getprop ro.product.model; uname -a; command -v su',
        'for p in /sys/devices/system/cpu/cpufreq/policy*; do '
        'echo POLICY:$p; '
        'for n in scaling_min_freq scaling_max_freq scaling_cur_freq scaling_governor; do '
        'echo CONTROL:$n; ls -l $p/$n; cat $p/$n; '
        'if test -w $p/$n; then echo WRITABLE; else echo NOT_WRITABLE; fi; done; done',
        'for p in /sys/devices/system/cpu/cpufreq/policy*; do '
        'echo SAME_GOVERNOR_WRITE:$p; g=$(cat $p/scaling_governor) || exit 1; '
        'printf "%s" "$g" > $p/scaling_governor; done',
        'for p in /sys/class/devfreq/*; do echo DEVFREQ:$p; '
        'for n in min_freq max_freq cur_freq governor; do '
        'echo CONTROL:$n; ls -l $p/$n; cat $p/$n; done; done',
    ]
    rows = []
    for command in commands:
        cmd = [ADB, '-s', SERIAL, 'shell', command]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        rows.append(dict(command=cmd, returncode=result.returncode,
                         stdout=result.stdout, stderr=result.stderr))
    report = dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  commands=rows,
                  status='UNVERIFIED_CLOCKS_NO_BENCHMARK',
                  limits=['No root/install attempts; no performance-mode assumption.',
                          'No workload or OFF/ON measurements launched.',
                          'Access evidence only; fixed clocks require a separate verified gate.'])
    (args.out / 'clock-preflight.json').write_text(json.dumps(report, indent=2))
    print(report['status'])


if __name__ == '__main__':
    main()
