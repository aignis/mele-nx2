"""Compare unaligned SIMD accesses with MMU off, Normal RAM and Device RAM."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
from run import publish


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--clang', type=Path, default=Path('C:/Program Files/LLVM/bin/clang.exe'))
    ap.add_argument('--qemu', type=Path, default=Path('C:/Program Files/qemu/qemu-system-aarch64.exe'))
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.output_root = args.out.resolve()
    runs = args.output_root / 'runs'
    runs.mkdir(parents=True, exist_ok=True)
    args.out = Path(tempfile.mkdtemp(prefix='run-', dir=runs))
    source = Path(__file__).resolve().parent
    captured = args.out / 'memory-input.S'
    captured.write_bytes((source / 'memory_type.S').read_bytes())
    cases = []
    for mode, label in enumerate(('mmu-off', 'normal', 'device-alias')):
        elf = args.out / (label + '.elf')
        command = [str(args.clang), '--target=aarch64-none-elf', '-march=armv8.2-a', '-nostdlib', '-fuse-ld=lld', '-DMODE=' + str(mode), '-Wl,-T,' + str(source / 'link.ld'), str(captured), '-o', str(elf)]
        try:
            subprocess.run(command, capture_output=True, check=True)
            qemu = [str(args.qemu), '-M', 'virt', '-cpu', 'max', '-m', '128', '-nographic', '-monitor', 'none', '-nic', 'none', '-semihosting-config', 'enable=on,target=native', '-kernel', str(elf)]
            timeout, code = False, None
            try:
                result = subprocess.run(qemu, stdin=subprocess.DEVNULL, capture_output=True, timeout=2, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                output, error, code = result.stdout, result.stderr, result.returncode
            except subprocess.TimeoutExpired as exc:
                timeout = True
                output, error = exc.stdout or b'', exc.stderr or b''
            (args.out / (label + '.stdout.log')).write_bytes(output)
            (args.out / (label + '.stderr.log')).write_bytes(error)
            text = output.decode('utf-8', 'replace')
            passed = (not timeout and code == 0 and 'RESULT: PASS' in text) if mode == 1 else (not timeout and code == 1 and 'BEGIN unaligned Q' in text and 'EXPECTED ALIGNMENT: EC=0x25 WnR=1 DFSC=0x21' in text and 'RESULT:' not in text)
            cases.append(dict(case=label, result='PASS' if passed else 'FAIL', timed_out=timeout, exit_code=code))
            print(label + ': ' + cases[-1]['result'] + '\n' + text)
        except (OSError, subprocess.CalledProcessError) as exc:
            publish(dict(result='ERROR', error=str(exc), cases=cases), args)
            if isinstance(exc, subprocess.CalledProcessError): print(exc.stderr.decode('utf-8', 'replace'))
            return 1
    report = dict(result='PASS' if all(c['result'] == 'PASS' for c in cases) else 'FAIL', cases=cases, source_sha256=hashlib.sha256(captured.read_bytes()).hexdigest(), game_data_used=False, production_modified=False)
    publish(report, args)
    print('artifacts: ' + str(args.out))
    return 0 if report['result'] == 'PASS' else 1


if __name__ == '__main__': raise SystemExit(main())
