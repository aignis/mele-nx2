"""SYNTHETIC adapter -> converter; real adapter, fake clocks/hash/VM/libnx."""
import importlib.util
import json
from pathlib import Path
import subprocess

R = Path(__file__).resolve().parents[2]
O = Path('/mnt/v/masseffect/me1-sw2/out/t2729')
T = Path('/tmp/me1-build/t2729')
T.mkdir(parents=True, exist_ok=True)
O.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('convert', R/'scripts/t2726/convert.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
cc = ['cc', '-std=gnu11', '-g', '-Wall', '-Wextra', '-Werror',
      '-Wno-misleading-indentation', '-fsanitize=address,undefined',
      '-Dclock_gettime=cal_test_clock_gettime', '-I'+str(R/'tests/t2729'),
      '-I'+str(R/'runtime/switch/source'), str(R/'tests/t2729/adapter.c'),
      str(R/'runtime/switch/source/lift_calibration.c'), '-o', str(T/'adapter')]
p = subprocess.run(cc, text=True, capture_output=True)
(O/'adapter-build.log').write_text(p.stdout+p.stderr)
assert p.returncode == 0, p.stderr
identity = dict(capture_build='a'*32, base_sha256=c.BASE, guest_sha256=c.GUEST,
                fixture_kind='SYNTHETIC_ADAPTER_HASH_VM_CLOCK_DOUBLES')
results = {}
for case in ('valid','off','early','clock','held','overflow','reversal','contention'):
    d=O/'synthetic'/case
    d.mkdir(parents=True, exist_ok=True)
    flag=d/'sdmc:/me1/calibration.enable'
    flag.parent.mkdir(parents=True, exist_ok=True)
    if case!='off': flag.write_bytes(b'T2717 CALIBRATION ONLY\n')
    (flag.parent/'guest_image.bin').write_bytes(bytes(128))
    capture=d/'calibration.jsonl'
    # Test-owned synthetic output only, allowing repeatable O_EXCL execution.
    if capture.exists(): capture.unlink()
    p=subprocess.run([str(T/'adapter'),case],cwd=d,text=True,capture_output=True)
    (d/'adapter.log').write_text(p.stdout+p.stderr)
    assert p.returncode==0,(case,p.stderr)
    if case=='off':
        assert not capture.exists()
        results[case]='PASS_OFF_NO_CAPTURE'
        continue
    try:
        cfg, receipt=c.convert(capture.read_bytes(),identity)
        assert case=='valid',case
        assert 'press=100,200,1\n' in cfg and 'enabled=0\n' in cfg
        assert receipt['scene_ready'] is None
        (d/'autobench.cfg').write_text(cfg)
        (d/'conversion.json').write_text(json.dumps(receipt,indent=2)+'\n')
        results[case]='PASS_CONVERTED_DISABLED'
    except (ValueError,KeyError) as e:
        assert case!='valid',str(e)
        results[case]='PASS_REJECTED: '+str(e)
(O/'adapter-results.json').write_text(json.dumps(dict(task='T2729',results=results,
    limits='SYNTHETIC, not physical calibration, crypto, VM or live layout validation'),indent=2)+'\n')
print(json.dumps(results,indent=2))
