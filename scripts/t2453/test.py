"""Offline checks plus ON activation of the exact delivered ELF under QEMU."""
from pathlib import Path
import sys,subprocess,json,hashlib,os,importlib.util
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2453')
subprocess.run([sys.executable,str(W/'scripts/t2450/test.py')],check=True)
spec=importlib.util.spec_from_file_location('adapter',W/'scripts/t2453/transform.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=m.transform((W/'scripts/t2039/main.c').read_text());assert s.count('if(name)t2453_after(name,a,ret);')==1
assert 't1966_check_stability();' not in s and 'mask!=0x4000' in s
# Active monitor imports without transport and shares the tested validator.
spec=importlib.util.spec_from_file_location('active_monitor',W/'scripts/t2453/monitor.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert callable(m.validate)
v=json.loads((O/'verification.json').read_text());elf=Path(v['binary']['path']);assert hashlib.sha256(elf.read_bytes()).hexdigest()==v['binary']['sha256']
# No game/image is loaded. Uses same main marker path, sampler and linked retained HLE.
p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(elf)],env=dict(os.environ,ME1_T2453_SELFTEST='1',ME1_RING_WITNESS='1'),cwd=O,capture_output=True,text=True,timeout=60)
(O/'qemu-on.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
assert 'RING_WITNESS active=1' in p.stdout+p.stderr and 'T2453_ARMED' in p.stdout
assert 'PASS_T2453_EXACT_ELF_HLE_DELIVERY_10_READS' in p.stdout and 'RING_INVARIANT_FAIL' not in p.stdout+p.stderr
result=dict(status='PASS_OFFLINE_MONITOR_AND_QEMU_ON',binary_sha256=v['binary']['sha256'],monitor_negative_cases=9,hle_reads=10,marker_activation='OFF before marker; ON after marker',ring_scope='activation on exact ELF; directed corrected hook path inherited from T2434',game_displacement='NOT_OBSERVED')
(O/'tests.json').write_text(json.dumps(result,indent=2));print(result['status'])
