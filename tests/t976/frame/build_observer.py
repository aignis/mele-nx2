import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=Path(__file__).resolve().parent;o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
assert not (o/'frame-snapshot').exists()
cmd=['aarch64-linux-gnu-gcc','-O2','-Wall','-Wextra','-Werror','-static',str(r/'snapshot.c'),'-o',str(o/'frame-snapshot')];subprocess.run(cmd,check=True)
(o/'observer-build.json').write_text(json.dumps(dict(command=cmd,source_sha256=hashlib.sha256((r/'snapshot.c').read_bytes()).hexdigest(),binary_sha256=hashlib.sha256((o/'frame-snapshot').read_bytes()).hexdigest()),indent=2)+'\n')
