from pathlib import Path
import subprocess,tempfile
repo=Path(__file__).resolve().parents[2]
header=(repo/'tests/t462_color_clean/switch-src/shader_recompiler/runtime_info.h').read_text()
a=header.index('// Compact export slots');b=header.index('\nstruct ',a)
test=(repo/'tests/t435_mrt_remap/remap_test.cpp').read_text()
x=test.index('// Compact export slots');y=test.index('\nint main()',x)
# Compile the exact function shipped in the Switch snapshot, with the existing register stub.
with tempfile.TemporaryDirectory() as tmp:
 source=Path(tmp)/'test.cpp';exe=Path(tmp)/'test'
 source.write_text(test[:x]+header[a:b]+test[y:])
 subprocess.run(['g++','-std=c++23',str(source),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
print('remap_test PASS (production Switch template, sparse masked/unbound CB followed by live CB)')
