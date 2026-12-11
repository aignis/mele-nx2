from pathlib import Path
import sys,json,subprocess,hashlib
out=Path('/mnt/v/masseffect/me1-sw2/out')/sys.argv[1];m=json.loads((out/'manifest.json').read_text());binary=Path(m['binary']['path']);assert hashlib.sha256(binary.read_bytes()).hexdigest()==m['binary']['sha256']
s=subprocess.check_output(['aarch64-linux-gnu-nm',str(binary)],text=True)
wanted=['lift_hle_calls','lift_fast_hle_calls','recomp_lookup_calls','vo_flips','g_threads']
d={x.split()[-1]:int(x.split()[0],16) for x in s.splitlines() if len(x.split())==3 and x.split()[-1] in wanted};assert len(d)==len(wanted);(out/'symbols.json').write_text(json.dumps(d)+'\n')
