"""Prepare a fresh attempt from a preserved, independently validated Thor package."""
from pathlib import Path
import sys,shutil,json,hashlib
R=Path('V:/masseffect/me1-sw2');source=R/'out'/sys.argv[1];name=sys.argv[2];assert name.replace('-','').isalnum();out=R/'out'/name;out.mkdir(exist_ok=False)
m=json.loads((source/'manifest.json').read_text());binary=Path(m['binary']['path'].replace('/mnt/v/','V:/'))
assert hashlib.sha256(binary.read_bytes()).hexdigest()==m['binary']['sha256']
for n in ['manifest.json','heap-test.json','task-test.json','save-inventory.json']:shutil.copyfile(source/n,out/n)
shutil.copytree(source/'seed',out/'seed')
print(out)
