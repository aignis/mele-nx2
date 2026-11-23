"""Export exact E2 commit without checking it out into any shared branch (Windows)."""
from pathlib import Path
import subprocess,json,hashlib
project=Path(__file__).resolve().parents[2];sha='70ce88ae33ce38541333a3ecad8fb90a3f25184b'
archive=project.parent/'e3-t8b-pair-input.tar'
cmd=['git','-C',project.as_posix(),'archive',sha,'runtime/switch/source','runtime/switch/test/test_videoout.c','tests/e2_videocore_bridge','docs/t8b-paired-submit-contract.md'];data=subprocess.run(cmd,capture_output=True,check=True).stdout;archive.write_bytes(data)
# Project worktree lives beneath the repository out/ directory.
source='/mnt/v/masseffect/me1-sw2/out/e3-t8b-pair-input.tar'
code="from pathlib import Path;import tarfile,json; r=Path.home()/'e3-t8b-pair-20261123';r.mkdir(exist_ok=True);d=r/'e2';d.mkdir(exist_ok=True);f=tarfile.open("+repr(source)+");assert all(not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in f.getmembers());f.extractall(d);(r/'input.json').write_text(json.dumps("+repr(dict(e2=sha,tar_sha256=hashlib.sha256(data).hexdigest(),git_command=cmd))+",indent=2))"
subprocess.run(['wsl','-d','Ubuntu','--','python3','-c',code],check=True)
print(sha,hashlib.sha256(data).hexdigest())
