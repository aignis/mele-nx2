#!/usr/bin/env python3
"""Host check of the statistics used by the hardware probe."""
from pathlib import Path
import subprocess
import tempfile
source = (Path(__file__).parent / "source/main.c").read_text()
functions = source[source.index("static int compare_double"):source.index("static int test_mode")]
harness = "#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#define FRAMES 600\n#define record printf\n" + functions
harness += "int main(void) { double samples[600]; for(int i=0;i<600;i++)samples[i]=i; summarize(\"test\",\"ramp\",samples); for(int i=0;i<600;i++)samples[i]=16.666; summarize(\"test\",\"fifo\",samples); }"
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "stats.c"
    exe = Path(tmp) / "stats"
    src.write_text(harness)
    subprocess.run(["cc", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(exe)], check=True)
    out = subprocess.check_output([str(exe)], text=True)
assert "median_ms=299.500000 p95_ms=569.000000" in out
assert "metric=ramp lo_ms=100 hi_ms=inf count=500" in out
assert "median_ms=16.666000 p95_ms=16.666000" in out
assert "metric=fifo lo_ms=16 hi_ms=lo+1 count=600" in out
print("PASS median, nearest-rank p95, 1ms bins and overflow")
