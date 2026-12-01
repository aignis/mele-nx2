import subprocess
from pathlib import Path
O=Path('V:/masseffect/me1-sw2/out/135-136-crash-retrieval')
r=subprocess.run(['python','tools/sw2_ftp','ls','/switch'],capture_output=True);(O/'switch-list.txt').write_bytes(r.stdout);(O/'switch-list-errors.txt').write_bytes(r.stderr);print('\n'.join(l for l in r.stdout.decode(errors='replace').splitlines() if any(x in l.lower() for x in ['log','crash','fatal','boot','error','dump'])))
