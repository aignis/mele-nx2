from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2249-f3-resume');B=Path('/tmp/me1-build/t2249-context');B.mkdir(exist_ok=True,parents=True)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-I'+str(W/'runtime/bare'),str(W/'scripts/t2249/context_qemu.c'),str(W/'scripts/t2249/context_qemu.S'),str(W/'runtime/bare/guest_context.S'),'-o',str(B/'context-test')];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(B/'context-test')],text=True,capture_output=True,check=True);print(p.stdout);(O/'context-qemu.log').write_text(p.stdout+p.stderr)
(O/'context-qemu.json').write_text(json.dumps(dict(status='PASS_QEMU_RUNTIME_HELPER_ONLY',cases=32,command=cmd,source_hashes={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [W/'scripts/t2249/context_qemu.c',W/'scripts/t2249/context_qemu.S',W/'runtime/bare/guest_context.S']},limits=['Runtime helper ABI only; not full corpus equivalence or Normandy gate']),indent=2)+'\n')
