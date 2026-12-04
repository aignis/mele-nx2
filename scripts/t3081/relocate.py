from pathlib import Path
import subprocess,json,hashlib,struct
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3081/measured';q=json.loads((R/'out/t3074/link-receipt.json').read_text());cmd=json.loads((O/'prototype.json').read_text())['command'];C=commit=json.loads((O/'counters.o.receipt.json').read_text())['sources'][0]['commit']
s=(W/'scripts/t3081/build.py').read_text();exec(s[s.index('# Relocate the unchanged'):])
