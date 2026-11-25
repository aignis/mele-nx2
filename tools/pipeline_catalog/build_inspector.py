from pathlib import Path
import argparse,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--commands',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
commands=dict(json.loads(a.commands.read_text()));c=commands['main'].copy();c[c.index('-c')+1]=str(Path(__file__).with_name('inspect.cpp'));old=c[c.index('-o')+1];c[c.index('-o')+1]=str(a.out/'inspect.o');subprocess.run(c,check=True)
c=commands['link'].copy();c=[str(a.out/'inspect.o') if x==old else x for x in c];c[c.index('-o')+1]=str(a.out/'inspect');subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',check=True)
