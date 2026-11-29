import json,sys
from pathlib import Path
BANK=Path('/home/icasula/e2-t897-equivalence')
source=BANK/'tests/t886/run72.py';s=source.read_text()
needle="env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}"
assert s.count(needle)==1
s=s.replace(needle,"if build.get('t933_root'):cmd[-1:-1]=['-E','ME1_GAME_ROOT='+build['t933_root']]\n"+needle)
sys.path.insert(0,str(BANK/'tests/t886'))
exec(compile(s,str(source),'exec'),dict(__name__='__main__',__file__=str(source)))
