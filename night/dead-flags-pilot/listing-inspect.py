from pathlib import Path
import subprocess
O=Path(__file__).resolve().parent
r=subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c','-mcpu=cortex-a78c+crypto','-Wa,-aln',str(O/'off-code_008.s'),'-o','/tmp/me1-build/t1783/off-listing.o'],capture_output=True,text=True);assert r.returncode==0,r.stderr
(O/'off-listing.txt').write_text(r.stdout)
print('\n'.join(r.stdout.splitlines()[:24]))
