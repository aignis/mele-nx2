"""Reproduce historic rejection with a tiny test ELF; never profiles historic PCs."""
from pathlib import Path
import json
from test_analysis import Analysis
import analyze_host_sample as m
Analysis.setUpClass()
try:
    report = m.analyze(Path(__file__).with_name("historical.log"), Analysis.elf,
                       Analysis.digest, 435255, 0,
                       "synthetic ELF fixed -Ttext=0x400000, no runtime relocation")
    report["example_only"] = "Historical samples rejected before resolution; test ELF is NOT the historic ELF."
    print(json.dumps(report, indent=2))
finally:
    Analysis.tearDownClass()
