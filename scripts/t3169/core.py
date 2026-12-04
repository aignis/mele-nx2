from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3169');O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3169');B.mkdir(parents=True,exist_ok=True)
cmd=['clang++-19','-std=c++23','-O1','-fsanitize=address,undefined','-I'+str(W/'renderer/base133/layers/01'),str(W/'scripts/t3157/ledger.cpp'),'-o',str(B/'ledger')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'ledger')],capture_output=True,text=True);(O/'ledger.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'core-test-v2.json').write_text(json.dumps(dict(status='PASS_DETERMINISTIC_CORE',binary_sha256=hashlib.sha256((B/'ledger').read_bytes()).hexdigest(),limits='Deterministic common-point accounting under host ASan/UBSan; separate real-hook QEMU and Switch results are recorded in joint-test.json and objects.json'),indent=2));print(p.stdout)
