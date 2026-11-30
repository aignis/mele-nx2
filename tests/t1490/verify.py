from pathlib import Path
import subprocess,struct,json,hashlib
import sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path('/mnt/v/masseffect/me1-sw2/out/126-cpu-jumptable')
Q=O/'qemu'
def run(a):subprocess.run(a,check=True,cwd=Q)
run(['python3',str(O/'qemu-generate.py'),str(O)])
run(['gcc','-O0','-fPIE','-pie','test.c','native.S','-o','native'])
run(['aarch64-linux-gnu-gcc','-static','-O0','-march=armv8.4-a','-Wl,-Ttext-segment=0x10000000','test.c','arm.S','-o','arm'])
run(['./native',str(O/'guest_image.bin'),'native.bin'])
run(['qemu-aarch64-static','-cpu','max,sve=off','./arm',str(O/'guest_image.bin'),'arm.bin'])
n=(Q/'native.bin').read_bytes();a=(Q/'arm.bin').read_bytes();step=648+0x160
assert len(n)==len(a)==32*step
bad=[]
for k in range(32):
 x,y=n[k*step:(k+1)*step],a[k*step:(k+1)*step]
 diff=[i for i,(u,v) in enumerate(zip(x,y)) if u!=v]
 if diff:bad.append(dict(case=k,differences=diff))
r=dict(status='FAIL' if bad else 'PASS',cases=32,targets=4,cases_per_target=8,gpr=16,vectors=32,compared_stack_bytes=0x160,compare_flags='CF ZF SF OF',failures=bad,native_sha256=hashlib.sha256(n).hexdigest(),qemu_sha256=hashlib.sha256(a).hexdigest(),scope='Actual original x86 bytes 0x57f3eb..0x57f590 vs actual regenerated ARM translation, stop at merge; three controlled external providers; not full function or physical Horizon')
(Q/'comparison.json').write_text(json.dumps(r,indent=2)+'\n')
assert not bad,bad
print('PASS: 32 native/QEMU cases, all four recovered targets, GPR/SIMD/flags/stack effects identical')
